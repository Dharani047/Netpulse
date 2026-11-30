import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import NetPulseApp from './NetPulseApp'
import './index.css'
import './console.css'

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <NetPulseApp />
  </StrictMode>,
)
