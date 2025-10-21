# Koh-Popo Web UI

React-based web dashboard for the Koh-Popo web assurance framework.

## Features

- **Dashboard**: Overview of scan runs, findings, and system metrics
- **Scan Management**: Monitor and manage security scan executions
- **Findings Explorer**: View, filter, and export security vulnerabilities
- **File Upload**: Upload .koh files with automatic scan initiation
- **Plugin Management**: Enable/disable and configure security plugins
- **Authentication**: JWT-based user authentication

## Quick Start

### Development Setup

1. **Install dependencies:**
   ```bash
   npm install
   ```

2. **Set environment variables:**
   ```bash
   # Create .env file
   REACT_APP_API_BASE_URL=http://localhost:8000/api/v1
   ```

3. **Start development server:**
   ```bash
   npm start
   ```

4. **Open browser:**
   Navigate to http://localhost:3000

### Production Build

```bash
# Build for production
npm run build

# Serve built files (example)
npx serve -s build -p 3000
```

## Project Structure

```
src/
├── components/          # Reusable UI components
│   ├── Header.js       # Main navigation header
│   └── Sidebar.js      # Side navigation menu
├── contexts/           # React contexts
│   └── AuthContext.js  # Authentication state management
├── pages/              # Main application pages
│   ├── Dashboard.js    # Overview dashboard
│   ├── Runs.js        # Scan runs management
│   ├── Findings.js    # Security findings explorer
│   ├── Upload.js      # File upload interface
│   ├── Plugins.js     # Plugin management
│   └── Login.js       # Authentication page
├── services/          # API service layer
│   └── api.js         # HTTP client and API methods
├── App.js            # Main application component
├── index.js          # Application entry point
└── index.css         # Global styles
```

## Key Components

### Dashboard
- System overview with key metrics
- Recent scan runs table
- Findings distribution charts
- Real-time status updates

### Scan Runs
- Complete scan execution history
- Status monitoring with progress indicators
- Filter and search capabilities
- Detailed run information modals

### Findings Management
- Security vulnerability listings
- Severity-based filtering and sorting
- Detailed finding information with evidence
- Export capabilities (JSON, CSV)

### File Upload
- Drag-and-drop .koh file upload
- Project assignment and categorization
- Automatic scan initiation options
- Upload progress and status feedback

### Plugin Management
- Available plugins catalog
- Enable/disable plugin functionality
- Plugin configuration interfaces
- Installation from external sources

## API Integration

The UI communicates with the Koh-Popo API server through a centralized service layer:

```javascript
// Example API usage
import { scans, findings, captures } from './services/api';

// Start a scan
const result = await scans.start({
  capture_id: 'abc123',
  plugins: ['sqlmap', 'nikto']
});

// Get findings
const findings = await scans.getFindings(runId);

// Upload file
const upload = await captures.upload(file, project);
```

## Authentication

The application uses JWT-based authentication with automatic token management:

- Login credentials are validated against the API
- JWT tokens are stored securely in localStorage
- Automatic token refresh on API calls
- Route protection for authenticated users

## Styling and Theme

Built with Ant Design for consistent UI components:

- Responsive design for desktop and mobile
- Custom CSS for specialized components
- Configurable color scheme and branding
- Accessible design patterns

## State Management

- React Context for global state (authentication)
- Component-level state for UI interactions
- API state managed through service layer
- Real-time updates via polling

## Development Guidelines

### Adding New Pages

1. Create page component in `src/pages/`
2. Add route to `App.js`
3. Update sidebar navigation in `Sidebar.js`
4. Implement API integration if needed

### API Service Integration

1. Add API methods to `src/services/api.js`
2. Use consistent error handling patterns
3. Implement loading states in components
4. Handle authentication errors globally

### Styling Best Practices

1. Use Ant Design components when possible
2. Add custom CSS classes with descriptive names
3. Maintain responsive design patterns
4. Follow established color scheme

## Configuration

### Environment Variables

```bash
# API Configuration
REACT_APP_API_BASE_URL=http://localhost:8000/api/v1

# Optional: Custom branding
REACT_APP_COMPANY_NAME=YourCompany
REACT_APP_LOGO_URL=/path/to/logo.png
```

### Build Configuration

The application is configured with Create React App defaults:

- ES6+ JavaScript with Babel compilation
- CSS preprocessing and optimization
- Hot reloading in development
- Production build optimization
- Service worker for caching (optional)

## Deployment

### Docker Deployment

```dockerfile
# Example Dockerfile
FROM node:18-alpine as build
WORKDIR /app
COPY package*.json ./
RUN npm ci
COPY . .
RUN npm run build

FROM nginx:alpine
COPY --from=build /app/build /usr/share/nginx/html
COPY nginx.conf /etc/nginx/nginx.conf
EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
```

### Static Hosting

The built application is a static React app that can be hosted on:

- Netlify
- Vercel  
- AWS S3 + CloudFront
- GitHub Pages
- Any static file server

### Environment-Specific Configuration

Use build-time environment variables for different environments:

```bash
# Development
REACT_APP_API_BASE_URL=http://localhost:8000/api/v1

# Staging
REACT_APP_API_BASE_URL=https://staging-api.koh-popo.com/api/v1

# Production
REACT_APP_API_BASE_URL=https://api.koh-popo.com/api/v1
```

## Testing

```bash
# Run tests
npm test

# Run tests with coverage
npm test -- --coverage

# Run tests in CI mode
npm test -- --ci --coverage --watchAll=false
```

## Performance Optimization

- Code splitting with React.lazy()
- Image optimization and compression
- Bundle analysis with webpack-bundle-analyzer
- Caching strategies for API responses
- Virtualization for large data sets

## Security Considerations

- Input validation and sanitization
- XSS protection through React's built-in escaping
- CSRF protection via SameSite cookies
- Secure token storage practices
- Content Security Policy headers