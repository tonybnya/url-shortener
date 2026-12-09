import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { Toaster } from 'sonner'
import './index.css'
import App from './App.jsx'

createRoot(document.getElementById('root')).render(
  <StrictMode>
    <App />
    <Toaster
      position="bottom-left"
      toastOptions={{
        style: {
          borderRadius: 0,
          border: '3px solid #000',
          boxShadow: 'none',
          background: '#fff',
          color: '#000',
          fontFamily: "'Space Mono', monospace",
          width: 'min(26rem, calc(100vw - 2rem))',
        },
      }}
    />
  </StrictMode>,
)
