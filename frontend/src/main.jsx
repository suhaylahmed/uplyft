import React from 'react'
import ReactDOM from 'react-dom/client'
import { GoogleOAuthProvider } from '@react-oauth/google'
import App from './App.jsx'
import './index.css'

const GOOGLE_CLIENT_ID = import.meta.env.VITE_GOOGLE_CLIENT_ID || ''

// A tab left open across a deploy asks for page chunks that no longer exist;
// reloading picks up the new build. Reload at most once a minute, so a chunk that
// keeps failing ends at the ErrorBoundary instead of a reload loop.
window.addEventListener('vite:preloadError', () => {
    const lastReload = Number(sessionStorage.getItem('chunkReloadAt') || 0)
    if (Date.now() - lastReload < 60_000) return
    sessionStorage.setItem('chunkReloadAt', String(Date.now()))
    window.location.reload()
})

ReactDOM.createRoot(document.getElementById('root')).render(
    <React.StrictMode>
        <GoogleOAuthProvider clientId={GOOGLE_CLIENT_ID}>
            <App />
        </GoogleOAuthProvider>
    </React.StrictMode>,
)
