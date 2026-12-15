import React from 'react';
import { createRoot } from 'react-dom/client';
import { App } from './app.tsx';
import '@fontsource-variable/inter';
import '@fontsource-variable/noto-sans';
import './style.css';
const root = document.getElementById('root');
if (root)
    createRoot(root).render(<App />);
if (import.meta.env.PROD && 'serviceWorker' in navigator && location.hostname !== 'learn.jigyasapath.org')
    void navigator.serviceWorker.register('/sw.js').catch(() => { });
