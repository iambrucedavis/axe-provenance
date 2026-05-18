import React from 'react'
import ReactDOM from 'react-dom/client'
import { App } from './App'
import './index.css'

// Reuse a single root across HMR updates so dev never stacks app instances.
const el = document.getElementById('root')!
const store = window as unknown as { __axeRoot?: ReactDOM.Root }
const root = store.__axeRoot ?? (store.__axeRoot = ReactDOM.createRoot(el))

root.render(
  <React.StrictMode>
    <App />
  </React.StrictMode>,
)
