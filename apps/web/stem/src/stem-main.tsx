import React from 'react';
import { createRoot } from 'react-dom/client';
import { App } from '../../src/app.tsx';
import { StemTutor } from './stem-tutor.tsx';
import '@fontsource-variable/inter';
import '@fontsource-variable/noto-sans';
import '../../src/style.css';
import './stem.css';
const root=document.getElementById('root');
if(root)createRoot(root).render(<App TutorView={StemTutor} privateStem/>);
// This separate loopback-only entry intentionally never registers a service worker.
