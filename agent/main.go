package main

import (
	"crypto/tls"
	"encoding/json"
	"flag"
	"fmt"
	"io"
	"log"
	"net"
	"net/http"
	"os"
	"path/filepath"
	"strings"
	"sync"
	"time"

	"gopkg.in/yaml.v2"
)

// Configuration structure
type Config struct {
	Port             int               `yaml:"port"`
	ServerURL        string            `yaml:"server_url"`
	CaptureDir       string            `yaml:"capture_dir"`
	BufferSize       int               `yaml:"buffer_size"`
	UploadInterval   int               `yaml:"upload_interval"`
	EnableSSL        bool              `yaml:"enable_ssl"`
	Debug            bool              `yaml:"debug"`
	RedactedHeaders  []string          `yaml:"redacted_headers"`
	DomainPatterns   []string          `yaml:"domain_patterns"`
	TransparentProxy bool              `yaml:"transparent_proxy"`
	Performance      PerformanceConfig `yaml:"performance"`
	// TLS certificate paths for HTTPS interception
	CACertPath    string `yaml:"ca_cert_path"`
	ProxyCertPath string `yaml:"proxy_cert_path"`
	ProxyKeyPath  string `yaml:"proxy_key_path"`
}

type PerformanceConfig struct {
	BatchSize        int `yaml:"batch_size"`
	WorkerThreads    int `yaml:"worker_threads"`
	CompressionLevel int `yaml:"compression_level"`
}

// HTTP request/response capture
type HTTPCapture struct {
	ID              string            `json:"id"`
	Method          string            `json:"method"`
	URL             string            `json:"url"`
	Headers         map[string]string `json:"headers"`
	Body            string            `json:"body,omitempty"`
	ResponseStatus  int               `json:"response_status"`
	ResponseHeaders map[string]string `json:"response_headers"`
	ResponseBody    string            `json:"response_body,omitempty"`
	Timestamp       time.Time         `json:"timestamp"`
	Duration        float64           `json:"duration"`
	RemoteAddr      string            `json:"remote_addr"`
}

// Global variables
var (
	config      Config
	captures    []HTTPCapture
	capturesMux sync.RWMutex
	httpClient  *http.Client     // Shared HTTP client for connection reuse
	tlsCert     *tls.Certificate // TLS certificate for HTTPS interception
)

// Load configuration
func loadConfig() {
	configFiles := []string{"config-enhanced.yaml", "config.yaml", "debug_config.yaml"}
	var configData []byte
	var err error

	for _, filename := range configFiles {
		configData, err = os.ReadFile(filename)
		if err == nil {
			log.Printf("Loaded config from: %s", filename)
			break
		}
	}

	if err != nil {
		log.Println("No config file found, using defaults")
		config = Config{
			Port:             6969,
			ServerURL:        "http://localhost:8000",
			CaptureDir:       "./captures",
			BufferSize:       1000,
			UploadInterval:   30,
			EnableSSL:        true,
			Debug:            false,
			RedactedHeaders:  []string{"authorization", "cookie", "x-api-key"},
			DomainPatterns:   []string{}, // Empty by default - forward all, capture none unless specified
			TransparentProxy: true,
			Performance: PerformanceConfig{
				BatchSize:        50,
				WorkerThreads:    4,
				CompressionLevel: 6,
			},
		}
	} else {
		err = yaml.Unmarshal(configData, &config)
		if err != nil {
			log.Fatalf("Error parsing config: %v", err)
		}
	}

	// Ensure capture directory exists
	os.MkdirAll(config.CaptureDir, 0755)

	if config.Debug {
		log.Printf("Config loaded: %+v", config)
	}
}

// Load TLS certificate for HTTPS interception
func loadTLSCertificate() {
	if !config.EnableSSL {
		if config.Debug {
			log.Printf("SSL disabled, skipping certificate loading")
		}
		return
	}

	// Set default certificate paths if not specified
	if config.ProxyCertPath == "" {
		config.ProxyCertPath = "certs/proxy-cert.pem"
	}
	if config.ProxyKeyPath == "" {
		config.ProxyKeyPath = "certs/proxy-key.pem"
	}

	// Load the certificate and key
	cert, err := tls.LoadX509KeyPair(config.ProxyCertPath, config.ProxyKeyPath)
	if err != nil {
		log.Printf("Warning: Failed to load TLS certificate from %s/%s: %v",
			config.ProxyCertPath, config.ProxyKeyPath, err)
		log.Printf("HTTPS interception will use tunnel mode (no content analysis)")
		return
	}

	tlsCert = &cert
	if config.Debug {
		log.Printf("TLS certificate loaded successfully from %s/%s",
			config.ProxyCertPath, config.ProxyKeyPath)
	}
}

// Redact sensitive headers
func redactHeaders(headers map[string]string) map[string]string {
	redacted := make(map[string]string)
	for key, value := range headers {
		isRedacted := false
		for _, redactedHeader := range config.RedactedHeaders {
			if strings.EqualFold(key, redactedHeader) {
				redacted[key] = "[REDACTED]"
				isRedacted = true
				break
			}
		}
		if !isRedacted {
			redacted[key] = value
		}
	}
	return redacted
}

// Check if domain should be captured based on patterns
func shouldCaptureRequest(host string) bool {
	if config.Debug {
		log.Printf("Checking capture for host: %s", host)
	}

	// If no domain patterns specified, don't capture anything
	if len(config.DomainPatterns) == 0 {
		if config.Debug {
			log.Printf("No domain patterns configured - not capturing")
		}
		return false
	}

	// Extract hostname without port
	hostname := host
	if colonIndex := strings.Index(host, ":"); colonIndex != -1 {
		hostname = host[:colonIndex]
	}

	if config.Debug {
		log.Printf("Extracted hostname: %s from host: %s", hostname, host)
	}

	// ALWAYS exclude localhost/127.0.0.1 to prevent proxy loops
	if hostname == "localhost" || hostname == "127.0.0.1" || hostname == "::1" {
		if config.Debug {
			log.Printf("Domain %s excluded (localhost) - preventing proxy loop", hostname)
		}
		return false
	}

	// Check each pattern
	if config.Debug {
		log.Printf("Checking patterns: %v", config.DomainPatterns)
	}
	for _, pattern := range config.DomainPatterns {
		matches := matchDomainPattern(hostname, pattern)
		if config.Debug {
			log.Printf("Pattern %s matches %s: %v", pattern, hostname, matches)
		}
		if matches {
			if config.Debug {
				log.Printf("Domain %s matches pattern %s - will capture", hostname, pattern)
			}
			return true
		}
	}

	if config.Debug {
		log.Printf("Domain %s does not match any patterns - forwarding only", hostname)
	}
	return false
}

// Match domain against pattern (supports wildcards)
func matchDomainPattern(domain, pattern string) bool {
	// "*" matches everything
	if pattern == "*" {
		return true
	}

	// Exact match
	if domain == pattern {
		return true
	}

	// Wildcard subdomain match (e.g., "*.example.com" matches "api.example.com")
	if strings.HasPrefix(pattern, "*.") {
		suffix := pattern[2:] // Remove "*."
		return strings.HasSuffix(domain, "."+suffix) || domain == suffix
	}

	// Wildcard prefix match (e.g., "example.*" matches "example.com")
	if strings.HasSuffix(pattern, "*") {
		prefix := pattern[:len(pattern)-1] // Remove "*"
		return strings.HasPrefix(domain, prefix)
	}

	return false
}

// HTTP proxy handler
func proxyHandler(w http.ResponseWriter, r *http.Request) {
	// Add panic recovery to prevent server crashes
	defer func() {
		if r := recover(); r != nil {
			log.Printf("PANIC in proxyHandler: %v", r)
			http.Error(w, "Internal Server Error", http.StatusInternalServerError)
		}
	}()

	if config.Debug {
		log.Printf("Received request: %s %s from %s", r.Method, r.URL.String(), r.RemoteAddr)
	}

	// Handle CONNECT requests for HTTPS tunneling
	if r.Method == "CONNECT" {
		if config.Debug {
			log.Printf("Handling CONNECT request for: %s", r.Host)
		}
		connectHandler(w, r)
		return
	}

	startTime := time.Now()

	// Determine if we should capture this request
	shouldCapture := shouldCaptureRequest(r.Host)

	// Create capture record only if we should capture
	var capture *HTTPCapture
	if shouldCapture {
		capture = &HTTPCapture{
			ID:         fmt.Sprintf("cap_%d", time.Now().UnixNano()),
			Method:     r.Method,
			URL:        r.URL.String(),
			Headers:    make(map[string]string),
			Timestamp:  startTime,
			RemoteAddr: r.RemoteAddr,
		}
	}

	// Copy request headers and read body only if capturing
	var bodyReader io.Reader = r.Body
	if shouldCapture && capture != nil {
		// Copy request headers
		for key, values := range r.Header {
			capture.Headers[key] = strings.Join(values, ", ")
		}
		capture.Headers = redactHeaders(capture.Headers)

		// Read request body if present with size limits for security
		const maxBodySize = 1024 * 1024 // 1MB limit
		if r.ContentLength > 0 && r.ContentLength < maxBodySize {
			// Use LimitReader to prevent memory exhaustion attacks
			limitedReader := io.LimitReader(r.Body, maxBodySize)
			bodyBytes, err := io.ReadAll(limitedReader)
			if err == nil {
				capture.Body = string(bodyBytes)
				bodyReader = strings.NewReader(capture.Body)
			}
		}
	}

	// Forward the request using shared client
	if httpClient == nil {
		// Initialize shared HTTP client with connection pooling
		httpClient = &http.Client{
			Timeout: 30 * time.Second,
			Transport: &http.Transport{
				TLSClientConfig: &tls.Config{
					InsecureSkipVerify: false, // FIXED: Enable certificate verification for security
					MinVersion:         tls.VersionTLS12,
				},
				MaxIdleConns:        100,
				MaxIdleConnsPerHost: 10,
				IdleConnTimeout:     90 * time.Second,
				DisableKeepAlives:   false,
			},
		}
	}

	// Build target URL for proxy requests
	var targetURL string
	if r.URL.IsAbs() {
		// Request has absolute URL (normal proxy request from browser)
		targetURL = r.URL.String()
	} else {
		// Request has relative URL - this might be a direct request to proxy
		// Check if this is a request to the proxy itself
		hostname := r.Host
		if colonIndex := strings.Index(r.Host, ":"); colonIndex != -1 {
			hostname = r.Host[:colonIndex]
		}

		// If this is a request to localhost/proxy itself, return 404
		if hostname == "localhost" || hostname == "127.0.0.1" || hostname == "::1" {
			if config.Debug {
				log.Printf("Direct request to proxy ignored: %s %s", r.Method, r.RequestURI)
			}
			http.Error(w, "Not Found - This is a proxy server", http.StatusNotFound)
			return
		}

		// Build absolute URL for non-localhost requests
		scheme := "http"
		if r.TLS != nil {
			scheme = "https"
		}
		targetURL = fmt.Sprintf("%s://%s%s", scheme, r.Host, r.RequestURI)
	}

	if config.Debug {
		log.Printf("Proxying %s request to: %s", r.Method, targetURL)
	}

	if config.Debug {
		log.Printf("Proxying %s %s -> %s", r.Method, r.URL.String(), targetURL)
	}

	req, err := http.NewRequest(r.Method, targetURL, bodyReader)
	if err != nil {
		if config.Debug {
			log.Printf("Failed to create request: %v", err)
		}
		http.Error(w, "Bad Request", http.StatusBadRequest)
		return
	}

	// Copy headers to forwarded request
	for key, values := range r.Header {
		for _, value := range values {
			req.Header.Add(key, value)
		}
	}

	// Make the request
	resp, err := httpClient.Do(req)
	if err != nil {
		if config.Debug {
			log.Printf("Proxy error: %v", err)
		}
		http.Error(w, "Bad Gateway", http.StatusBadGateway)
		return
	}
	defer resp.Body.Close()

	// Read response body for forwarding
	respBody, err := io.ReadAll(resp.Body)
	if err != nil {
		if config.Debug {
			log.Printf("Error reading response body: %v", err)
		}
		http.Error(w, "Internal Server Error", http.StatusInternalServerError)
		return
	}

	// Capture response only if we should capture
	if shouldCapture && capture != nil {
		capture.ResponseStatus = resp.StatusCode
		capture.ResponseHeaders = make(map[string]string)
		for key, values := range resp.Header {
			capture.ResponseHeaders[key] = strings.Join(values, ", ")
		}
		capture.ResponseHeaders = redactHeaders(capture.ResponseHeaders)

		// Store response body if not too large (prevent memory exhaustion)
		const maxResponseSize = 1024 * 1024 // 1MB limit
		if len(respBody) < maxResponseSize {
			capture.ResponseBody = string(respBody)
		}

		capture.Duration = time.Since(startTime).Seconds()

		// Store capture
		capturesMux.Lock()
		captures = append(captures, *capture)
		if len(captures) > config.BufferSize {
			captures = captures[1:] // Remove oldest capture
		}
		capturesMux.Unlock()
	}

	// Write response to client
	for key, values := range resp.Header {
		for _, value := range values {
			w.Header().Add(key, value)
		}
	}
	w.WriteHeader(resp.StatusCode)
	w.Write(respBody)

	if config.Debug {
		if shouldCapture && capture != nil {
			log.Printf("Captured: %s %s -> %d", capture.Method, capture.URL, capture.ResponseStatus)
		} else {
			log.Printf("Forwarded: %s %s -> %d", r.Method, r.URL.String(), resp.StatusCode)
		}
	}
}

// CONNECT handler for HTTPS tunneling
func connectHandler(w http.ResponseWriter, r *http.Request) {
	if r.Method != "CONNECT" {
		http.Error(w, "Method not allowed", http.StatusMethodNotAllowed)
		return
	}

	if config.Debug {
		log.Printf("CONNECT request to: %s", r.Host)
	}

	// Check if we should intercept this host
	shouldCapture := shouldCaptureRequest(r.Host)
	if config.Debug {
		log.Printf("Should capture %s: %v", r.Host, shouldCapture)
	}

	if !shouldCapture {
		if config.Debug {
			log.Printf("Host %s not in capture patterns, using tunnel mode", r.Host)
		}
		fallbackTunnelMode(w, r)
		return
	}

	// If TLS certificate is not loaded, fall back to tunnel mode
	if tlsCert == nil {
		if config.Debug {
			log.Printf("No TLS certificate loaded, using tunnel mode for %s", r.Host)
		}
		fallbackTunnelMode(w, r)
		return
	}

	// TLS interception mode - terminate TLS and analyze traffic
	if config.Debug {
		log.Printf("Starting TLS interception for: %s", r.Host)
	}

	// Send 200 Connection Established to client
	w.WriteHeader(http.StatusOK)

	// Get the underlying connection from the ResponseWriter
	hj, ok := w.(http.Hijacker)
	if !ok {
		http.Error(w, "Hijacking not supported", http.StatusInternalServerError)
		return
	}

	clientConn, _, err := hj.Hijack()
	if err != nil {
		if config.Debug {
			log.Printf("Failed to hijack connection: %v", err)
		}
		return
	}
	defer clientConn.Close()

	// Create TLS config for the client connection
	tlsConfig := &tls.Config{
		Certificates: []tls.Certificate{*tlsCert},
		ServerName:   extractHostname(r.Host),
	}

	// Wrap client connection with TLS
	tlsClientConn := tls.Server(clientConn, tlsConfig)
	defer tlsClientConn.Close()

	// Perform TLS handshake
	if err := tlsClientConn.Handshake(); err != nil {
		if config.Debug {
			log.Printf("TLS handshake failed for %s: %v", r.Host, err)
		}
		return
	}

	if config.Debug {
		log.Printf("TLS handshake successful for: %s", r.Host)
	}

	// Create HTTP server to handle the decrypted traffic
	httpHandler := http.HandlerFunc(func(w http.ResponseWriter, req *http.Request) {
		// Reconstruct the full URL
		scheme := "https"
		if req.URL.IsAbs() {
			// URL is already absolute
		} else {
			// Make URL absolute
			req.URL.Scheme = scheme
			req.URL.Host = r.Host
		}

		// Process the request through our normal HTTP handler
		proxyHandler(w, req)
	})

	// Serve HTTP over the TLS connection
	server := &http.Server{
		Handler:      httpHandler,
		ReadTimeout:  30 * time.Second,
		WriteTimeout: 30 * time.Second,
	}

	// Handle the connection
	server.Serve(&singleConnListener{conn: tlsClientConn})
}

// Fallback tunnel mode for when TLS interception is not possible
func fallbackTunnelMode(w http.ResponseWriter, r *http.Request) {
	if config.Debug {
		log.Printf("Starting fallback tunnel mode for: %s", r.Host)
	}

	// Establish connection to target server
	targetConn, err := net.DialTimeout("tcp", r.Host, 10*time.Second)
	if err != nil {
		if config.Debug {
			log.Printf("Failed to connect to target %s: %v", r.Host, err)
		}
		http.Error(w, "Bad Gateway", http.StatusBadGateway)
		return
	}
	defer targetConn.Close()

	if config.Debug {
		log.Printf("Successfully connected to target %s, sending 200 OK", r.Host)
	}

	// Send 200 Connection Established to client
	w.WriteHeader(http.StatusOK)

	// Get the underlying connection from the ResponseWriter
	hj, ok := w.(http.Hijacker)
	if !ok {
		http.Error(w, "Hijacking not supported", http.StatusInternalServerError)
		return
	}

	clientConn, _, err := hj.Hijack()
	if err != nil {
		if config.Debug {
			log.Printf("Failed to hijack connection: %v", err)
		}
		return
	}
	defer clientConn.Close()

	// Start bidirectional copying
	done := make(chan bool, 2)

	// Copy client to target
	go func() {
		defer func() { done <- true }()
		io.Copy(targetConn, clientConn)
	}()

	// Copy target to client
	go func() {
		defer func() { done <- true }()
		io.Copy(clientConn, targetConn)
	}()

	// Wait for either direction to close
	<-done

	if config.Debug {
		log.Printf("Tunnel closed: %s", r.Host)
	}
}

// Extract hostname from host:port
func extractHostname(host string) string {
	if colonIndex := strings.Index(host, ":"); colonIndex != -1 {
		return host[:colonIndex]
	}
	return host
}

// Single connection listener for serving HTTP over a single connection
type singleConnListener struct {
	conn net.Conn
	once sync.Once
}

func (l *singleConnListener) Accept() (net.Conn, error) {
	var conn net.Conn
	l.once.Do(func() {
		conn = l.conn
	})
	if conn != nil {
		return conn, nil
	}
	return nil, io.EOF
}

func (l *singleConnListener) Close() error {
	return nil
}

func (l *singleConnListener) Addr() net.Addr {
	return l.conn.LocalAddr()
}

// Health check endpoint
func healthHandler(w http.ResponseWriter, r *http.Request) {
	status := map[string]interface{}{
		"status":    "healthy",
		"timestamp": time.Now(),
		"captures":  len(captures),
		"config":    config,
	}

	w.Header().Set("Content-Type", "application/json")
	json.NewEncoder(w).Encode(status)
}

// Generate capture filename with format: subdomain_domainname_cap_epochtime.koh
func generateCaptureFilename(capture HTTPCapture) string {
	// Extract domain parts from the URL
	subdomain, domain := extractDomainParts(capture.URL)

	// Get epoch time from timestamp
	epochTime := capture.Timestamp.Unix()

	// Clean up domain parts for filename (replace problematic characters)
	subdomainClean := cleanFilenameComponent(subdomain)
	domainClean := cleanFilenameComponent(domain)

	// Create filename in format: subdomain_domainname_cap_epochtime.koh
	if subdomainClean != "" {
		return fmt.Sprintf("%s_%s_cap_%d.koh", subdomainClean, domainClean, epochTime)
	} else {
		return fmt.Sprintf("%s_cap_%d.koh", domainClean, epochTime)
	}
}

// Extract subdomain and domain from URL
func extractDomainParts(urlStr string) (subdomain, domain string) {
	// Try to parse the URL to get the host
	if strings.HasPrefix(urlStr, "/") {
		// Relative URL, can't extract domain
		return "", "unknown"
	}

	// Find the host part
	var host string
	if strings.Contains(urlStr, "://") {
		// Full URL with scheme
		parts := strings.Split(urlStr, "://")
		if len(parts) > 1 {
			hostPart := strings.Split(parts[1], "/")[0]
			// Remove port if present
			if colonIndex := strings.Index(hostPart, ":"); colonIndex != -1 {
				host = hostPart[:colonIndex]
			} else {
				host = hostPart
			}
		} else {
			return "", "unknown"
		}
	} else {
		// Just the host part
		if colonIndex := strings.Index(urlStr, ":"); colonIndex != -1 {
			host = urlStr[:colonIndex]
		} else {
			host = urlStr
		}
	}

	if host == "" {
		return "", "unknown"
	}

	// Split host into parts
	parts := strings.Split(host, ".")

	if len(parts) < 2 {
		// Single component like "localhost"
		return "", parts[0]
	} else if len(parts) == 2 {
		// Two parts like "example.com"
		return "", fmt.Sprintf("%s.%s", parts[0], parts[1])
	} else {
		// Three or more parts like "api.example.com" or "sub.api.example.com"
		// Take the last two parts as the main domain
		domain = fmt.Sprintf("%s.%s", parts[len(parts)-2], parts[len(parts)-1])

		// Everything else as subdomain
		if len(parts) > 2 {
			subdomainParts := parts[:len(parts)-2]
			subdomain = strings.Join(subdomainParts, ".")
		}

		return subdomain, domain
	}
}

// Clean filename component by replacing problematic characters
func cleanFilenameComponent(component string) string {
	if component == "" {
		return ""
	}

	// Replace problematic characters with underscores
	replacer := strings.NewReplacer(
		"/", "_",
		"\\", "_",
		":", "_",
		"*", "_",
		"?", "_",
		"\"", "_",
		"<", "_",
		">", "_",
		"|", "_",
		" ", "_",
		"\t", "_",
		"\n", "_",
		"\r", "_",
	)

	return replacer.Replace(component)
}

// Upload captures to server
func uploadCaptures() {
	if len(captures) == 0 {
		return
	}

	capturesMux.RLock()
	toUpload := make([]HTTPCapture, len(captures))
	copy(toUpload, captures)
	capturesMux.RUnlock()

	for _, capture := range toUpload {
		data, err := json.MarshalIndent(capture, "", "  ")
		if err != nil {
			log.Printf("Error marshaling capture: %v", err)
			continue
		}

		// Only save to file if user has specified domain patterns (not just forwarding)
		shouldSaveFile := len(config.DomainPatterns) > 0 && config.DomainPatterns[0] != ""
		if shouldSaveFile {
			// Save to file with new naming format: subdomain_domainname_cap_epochtime.koh
			filename := generateCaptureFilename(capture)
			filepath := filepath.Join(config.CaptureDir, filename)

			err = os.WriteFile(filepath, data, 0644)
			if err != nil {
				log.Printf("Error saving capture to file: %v", err)
				continue
			}

			if config.Debug {
				log.Printf("Saved capture to file: %s", filename)
			}
		}

		// Upload to server
		uploadURL := config.ServerURL + "/captures"
		resp, err := http.Post(uploadURL, "application/json", strings.NewReader(string(data)))
		if err != nil {
			if config.Debug {
				log.Printf("Upload error: %v", err)
			}
			continue
		}
		resp.Body.Close()

		if config.Debug {
			log.Printf("Uploaded capture: %s", capture.ID)
		}
	}

	// Clear uploaded captures
	capturesMux.Lock()
	captures = captures[:0]
	capturesMux.Unlock()
}

// Periodic upload routine
func startUploadRoutine() {
	ticker := time.NewTicker(time.Duration(config.UploadInterval) * time.Second)
	defer ticker.Stop()

	for range ticker.C {
		uploadCaptures()
	}
}

func main() {
	// Parse command line flags
	var portFlag = flag.Int("port", 0, "Port for IAST agent (overrides config)")
	var helpFlag = flag.Bool("help", false, "Show usage information")
	flag.Parse()

	if *helpFlag {
		fmt.Print(`
=======================================================
             KOH-POPO IAST AGENT
              koh-agent v1.0.0
=======================================================

USAGE:
    koh-agent [options]

OPTIONS:
    --port      Port number (overrides config file)
    --help      Show this help message

EXAMPLES:
    koh-agent                    # Use config file settings
    koh-agent --port 9090        # Override port to 9090

CONFIGURATION:
    The agent loads configuration from:
    - config-enhanced.yaml
    - config.yaml  
    - debug_config.yaml

FEATURES:
    [+] HTTP/HTTPS Proxy Server
    [+] Traffic Capture & Analysis
    [+] Real-time Upload to Server
    [+] Connection Pooling & Optimization

`)
		return
	}

	loadConfig()

	// Load TLS certificate for HTTPS interception
	loadTLSCertificate()

	// Override port if specified via flag
	if *portFlag != 0 {
		config.Port = *portFlag
		log.Printf("Port overridden via flag: %d", config.Port)
	}

	log.Printf("🛡️ Koh-Popo IAST Agent starting on port %d", config.Port)
	log.Printf("📊 Server URL: %s", config.ServerURL)
	log.Printf("📁 Capture directory: %s", config.CaptureDir)

	// Start upload routine
	// Temporarily disabled upload routine to isolate crash issue
	// go startUploadRoutine()

	// Set up HTTP server
	mux := http.NewServeMux()
	mux.HandleFunc("/", proxyHandler)
	mux.HandleFunc("/health", healthHandler)

	server := &http.Server{
		Addr:           fmt.Sprintf(":%d", config.Port),
		Handler:        mux,
		ReadTimeout:    15 * time.Second,
		WriteTimeout:   15 * time.Second,
		IdleTimeout:    60 * time.Second,
		MaxHeaderBytes: 1 << 20, // 1MB
	}

	log.Printf("✅ IAST Agent ready - listening on http://localhost:%d", config.Port)
	log.Printf("🔗 Configure browsers to use proxy: 127.0.0.1:%d", config.Port)

	if err := server.ListenAndServe(); err != nil {
		log.Fatalf("Server failed: %v", err)
	}
}
