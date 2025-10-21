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
	// New options for safer operation
	TunnelOnlyMode bool `yaml:"tunnel_only_mode"` // Skip TLS interception, just tunnel
	HTTPOnlyMode   bool `yaml:"http_only_mode"`   // Block HTTPS entirely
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
	Intercepted     bool              `json:"intercepted"` // Was this TLS intercepted or tunneled?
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
			TunnelOnlyMode:   false,
			HTTPOnlyMode:     false,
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
	if !config.EnableSSL || config.TunnelOnlyMode {
		if config.Debug {
			log.Printf("SSL disabled or tunnel-only mode, skipping certificate loading")
		}
		return
	}

	// Use absolute paths to avoid working directory issues
	workDir, _ := os.Getwd()
	proxyCertPath := config.ProxyCertPath
	proxyKeyPath := config.ProxyKeyPath

	if !filepath.IsAbs(proxyCertPath) {
		proxyCertPath = filepath.Join(workDir, proxyCertPath)
	}
	if !filepath.IsAbs(proxyKeyPath) {
		proxyKeyPath = filepath.Join(workDir, proxyKeyPath)
	}

	// Load the certificate and key
	cert, err := tls.LoadX509KeyPair(proxyCertPath, proxyKeyPath)
	if err != nil {
		log.Printf("Warning: Failed to load TLS certificate from %s/%s: %v", proxyCertPath, proxyKeyPath, err)
		log.Printf("HTTPS interception will use tunnel mode (no content analysis)")
		config.TunnelOnlyMode = true // Auto-fallback to tunnel mode
		return
	}

	tlsCert = &cert
	if config.Debug {
		log.Printf("TLS certificate loaded successfully from %s/%s", proxyCertPath, proxyKeyPath)
	}
}

// HTTP proxy handler with enhanced error recovery
func proxyHandler(w http.ResponseWriter, r *http.Request) {
	// Enhanced panic recovery
	defer func() {
		if recovered := recover(); recovered != nil {
			log.Printf("PANIC in proxyHandler: %v", recovered)
			// Try to send error response if headers not sent yet
			if !isResponseStarted(w) {
				http.Error(w, "Internal Server Error", http.StatusInternalServerError)
			}
		}
	}()

	if config.Debug {
		log.Printf("Received request: %s %s from %s", r.Method, r.URL.String(), r.RemoteAddr)
	}

	// Handle CONNECT requests for HTTPS tunneling
	if r.Method == "CONNECT" {
		handleConnectRequest(w, r)
		return
	}

	// Handle regular HTTP requests
	handleHTTPRequest(w, r)
}

// Check if response headers have been sent
func isResponseStarted(w http.ResponseWriter) bool {
	// This is a simple heuristic - in practice, Go's HTTP server
	// makes it hard to detect if headers were sent
	return false
}

// Handle CONNECT requests with multiple fallback options
func handleConnectRequest(w http.ResponseWriter, r *http.Request) {
	if config.Debug {
		log.Printf("CONNECT request to: %s", r.Host)
	}

	// Mode 1: HTTP-only mode - block HTTPS entirely
	if config.HTTPOnlyMode {
		if config.Debug {
			log.Printf("HTTP-only mode: blocking HTTPS request to %s", r.Host)
		}
		http.Error(w, "HTTPS not supported in HTTP-only mode", http.StatusMethodNotAllowed)
		return
	}

	// Mode 2: Tunnel-only mode - always tunnel, never intercept
	if config.TunnelOnlyMode {
		if config.Debug {
			log.Printf("Tunnel-only mode: tunneling to %s", r.Host)
		}
		safeTunnelMode(w, r)
		return
	}

	// Mode 3: Smart interception mode
	shouldCapture := shouldCaptureRequest(r.Host)
	if config.Debug {
		log.Printf("Should capture %s: %v", r.Host, shouldCapture)
	}

	if !shouldCapture {
		if config.Debug {
			log.Printf("Host %s not in capture patterns, using tunnel mode", r.Host)
		}
		safeTunnelMode(w, r)
		return
	}

	// If TLS certificate is not loaded, fall back to tunnel mode
	if tlsCert == nil {
		if config.Debug {
			log.Printf("No TLS certificate loaded, using tunnel mode for %s", r.Host)
		}
		safeTunnelMode(w, r)
		return
	}

	// Try TLS interception with fallback to tunnel on failure
	if config.Debug {
		log.Printf("Attempting TLS interception for: %s", r.Host)
	}

	err := attemptTLSInterception(w, r)
	if err != nil {
		if config.Debug {
			log.Printf("TLS interception failed for %s: %v, falling back to tunnel", r.Host, err)
		}
		safeTunnelMode(w, r)
		return
	}
}

// Safe tunnel mode with comprehensive error handling
func safeTunnelMode(w http.ResponseWriter, r *http.Request) {
	defer func() {
		if recovered := recover(); recovered != nil {
			log.Printf("PANIC in safeTunnelMode: %v", recovered)
		}
	}()

	if config.Debug {
		log.Printf("Starting safe tunnel mode for: %s", r.Host)
	}

	// Establish connection to target server with timeout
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
		log.Printf("Hijacking not supported")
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

	// Create a tunnel capture record
	if shouldCaptureRequest(r.Host) {
		capture := HTTPCapture{
			ID:          fmt.Sprintf("tunnel_%d", time.Now().UnixNano()),
			Method:      "CONNECT",
			URL:         fmt.Sprintf("https://%s", r.Host),
			Timestamp:   time.Now(),
			RemoteAddr:  r.RemoteAddr,
			Intercepted: false,
		}

		capturesMux.Lock()
		captures = append(captures, capture)
		if len(captures) > config.BufferSize {
			captures = captures[1:]
		}
		capturesMux.Unlock()

		if config.Debug {
			log.Printf("Recorded tunnel session: %s", capture.ID)
		}
	}

	// Start bidirectional copying with proper cleanup
	done := make(chan bool, 2)

	// Copy client to target
	go func() {
		defer func() {
			if recovered := recover(); recovered != nil {
				log.Printf("Panic in client->target copy: %v", recovered)
			}
			done <- true
		}()
		io.Copy(targetConn, clientConn)
	}()

	// Copy target to client
	go func() {
		defer func() {
			if recovered := recover(); recovered != nil {
				log.Printf("Panic in target->client copy: %v", recovered)
			}
			done <- true
		}()
		io.Copy(clientConn, targetConn)
	}()

	// Wait for either direction to close
	<-done

	if config.Debug {
		log.Printf("Tunnel closed: %s", r.Host)
	}
}

// Attempt TLS interception with proper error handling
func attemptTLSInterception(w http.ResponseWriter, r *http.Request) error {
	defer func() {
		if recovered := recover(); recovered != nil {
			log.Printf("PANIC in attemptTLSInterception: %v", recovered)
		}
	}()

	// Send 200 Connection Established to client
	w.WriteHeader(http.StatusOK)

	// Get the underlying connection from the ResponseWriter
	hj, ok := w.(http.Hijacker)
	if !ok {
		return fmt.Errorf("hijacking not supported")
	}

	clientConn, _, err := hj.Hijack()
	if err != nil {
		return fmt.Errorf("failed to hijack connection: %v", err)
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

	// Set handshake timeout
	tlsClientConn.SetDeadline(time.Now().Add(10 * time.Second))

	// Perform TLS handshake
	if err := tlsClientConn.Handshake(); err != nil {
		return fmt.Errorf("TLS handshake failed for %s: %v", r.Host, err)
	}

	// Remove deadline after successful handshake
	tlsClientConn.SetDeadline(time.Time{})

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
		handleHTTPRequest(w, req)
	})

	// Serve HTTP over the TLS connection
	server := &http.Server{
		Handler:      httpHandler,
		ReadTimeout:  30 * time.Second,
		WriteTimeout: 30 * time.Second,
	}

	// Handle the connection
	return server.Serve(&singleConnListener{conn: tlsClientConn})
}

// Handle regular HTTP requests
func handleHTTPRequest(w http.ResponseWriter, r *http.Request) {
	startTime := time.Now()

	// Determine if we should capture this request
	shouldCapture := shouldCaptureRequest(r.Host)

	// Create capture record only if we should capture
	var capture *HTTPCapture
	if shouldCapture {
		capture = &HTTPCapture{
			ID:          fmt.Sprintf("cap_%d", time.Now().UnixNano()),
			Method:      r.Method,
			URL:         r.URL.String(),
			Headers:     make(map[string]string),
			Timestamp:   startTime,
			RemoteAddr:  r.RemoteAddr,
			Intercepted: true,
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
					InsecureSkipVerify: false,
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

// Include all other functions from original (redactHeaders, shouldCaptureRequest, etc.)
// [Previous functions remain the same - truncated for brevity]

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

func shouldCaptureRequest(host string) bool {
	if config.Debug {
		log.Printf("Checking capture for host: %s", host)
	}

	if len(config.DomainPatterns) == 0 {
		if config.Debug {
			log.Printf("No domain patterns configured - not capturing")
		}
		return false
	}

	hostname := host
	if colonIndex := strings.Index(host, ":"); colonIndex != -1 {
		hostname = host[:colonIndex]
	}

	if config.Debug {
		log.Printf("Extracted hostname: %s from host: %s", hostname, host)
	}

	if hostname == "localhost" || hostname == "127.0.0.1" || hostname == "::1" {
		if config.Debug {
			log.Printf("Domain %s excluded (localhost) - preventing proxy loop", hostname)
		}
		return false
	}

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

func matchDomainPattern(domain, pattern string) bool {
	if pattern == "*" {
		return true
	}
	if domain == pattern {
		return true
	}
	if strings.HasPrefix(pattern, "*.") {
		suffix := pattern[2:]
		return strings.HasSuffix(domain, "."+suffix) || domain == suffix
	}
	if strings.HasSuffix(pattern, "*") {
		prefix := pattern[:len(pattern)-1]
		return strings.HasPrefix(domain, prefix)
	}
	return false
}

func extractHostname(host string) string {
	if colonIndex := strings.Index(host, ":"); colonIndex != -1 {
		return host[:colonIndex]
	}
	return host
}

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

func main() {
	var portFlag = flag.Int("port", 0, "Port for IAST agent (overrides config)")
	var tunnelOnlyFlag = flag.Bool("tunnel-only", false, "Enable tunnel-only mode (no TLS interception)")
	var httpOnlyFlag = flag.Bool("http-only", false, "Enable HTTP-only mode (block HTTPS)")
	var helpFlag = flag.Bool("help", false, "Show usage information")
	flag.Parse()

	if *helpFlag {
		fmt.Print(`
=======================================================
             KOH-POPO IAST AGENT (Enhanced)
              koh-agent v1.1.0
=======================================================

USAGE:
    koh-agent [options]

OPTIONS:
    --port         Port number (overrides config file)
    --tunnel-only  Use tunnel mode only (no TLS interception)
    --http-only    Block HTTPS requests (HTTP only)
    --help         Show this help message

EXAMPLES:
    koh-agent                       # Full TLS interception mode
    koh-agent --tunnel-only         # Safe tunnel mode only
    koh-agent --http-only           # HTTP requests only
    koh-agent --port 9090           # Override port to 9090

MODES:
    [+] Full TLS Interception: Decrypt and analyze HTTPS traffic
    [+] Tunnel-Only Mode: Pass-through HTTPS (safer, no analysis)
    [+] HTTP-Only Mode: Block HTTPS entirely (development)

`)
		return
	}

	loadConfig()
	loadTLSCertificate()

	// Override settings from command line
	if *portFlag != 0 {
		config.Port = *portFlag
		log.Printf("Port overridden via flag: %d", config.Port)
	}
	if *tunnelOnlyFlag {
		config.TunnelOnlyMode = true
		log.Printf("Tunnel-only mode enabled via flag")
	}
	if *httpOnlyFlag {
		config.HTTPOnlyMode = true
		log.Printf("HTTP-only mode enabled via flag")
	}

	log.Printf("🛡️ Koh-Popo IAST Agent starting on port %d", config.Port)
	log.Printf("📊 Server URL: %s", config.ServerURL)
	log.Printf("📁 Capture directory: %s", config.CaptureDir)

	if config.TunnelOnlyMode {
		log.Printf("🔒 Mode: Tunnel-only (HTTPS pass-through)")
	} else if config.HTTPOnlyMode {
		log.Printf("🚫 Mode: HTTP-only (HTTPS blocked)")
	} else {
		log.Printf("🔍 Mode: Full TLS interception")
	}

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
