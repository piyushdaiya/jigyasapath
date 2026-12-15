import React from 'react';
export function Icon({ name }: {
    name: string;
}) {
    const paths: Record<string, string> = { home: 'M3 10 12 3 21 10 M5 9v12h5v-7h4v7h5V9', learn: 'M3 5q5-2 9 2v14q-4-4-9-2z M21 5q-5-2-9 2v14q4-4 9-2z', ask: 'M5 8h14a2 2 0 0 1 2 2v8H3v-8a2 2 0 0 1 2-2 M12 8V4 M10 4h4 M7 12h1 M16 12h1 M9 15q3 3 6 0', practice: 'M5 19 7 13 18 2l4 4-11 11z M15 5l4 4 M4 21h16', experiments: 'M9 3h6 M10 3v7L4 20h16l-6-10V3 M7 15h10', revise: 'M20 10a8 8 0 0 0-14-5L3 8 M3 3v5h5 M4 14a8 8 0 0 0 14 5l3-3 M21 21v-5h-5', progress: 'M4 21V13h4v8z M10 21V8h4v13z M16 21V3h4v18z', settings: 'M12 3v4 M12 17v4 M3 12h4 M17 12h4 M6 6l3 3 M15 15l3 3 M6 18l3-3 M15 9l3-3 M16 12a4 4 0 1 1-8 0 4 4 0 0 1 8 0', more: 'M4 6h16 M4 12h16 M4 18h16', arrow: 'M5 12h14m-6-6 6 6-6 6', check: 'M4 12l5 5L20 6', math: 'M3 21V3l18 18z M7 17v-5l5 5z', science: 'M12 2v7 M12 15v7 M2 12h7 M15 12h7 M7 7l3 3 M14 14l3 3 M7 17l3-3 M14 10l3-3 M15 12a3 3 0 1 1-6 0 3 3 0 0 1 6 0' };
    return <svg className="icon" aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round"><path d={paths[name] || paths.more}/></svg>;
}
function Person({ x, y, pose = 0 }: {
    x: number;
    y: number;
    pose?: number;
}) { return <g transform={`translate(${x} ${y})`}><circle cy="-16" r="4" fill="currentColor" stroke="none"/><path d="M0 -10L-9 3H9ZM-9 3L0 16 9 3Z" fill="currentColor"/><path d={pose ? 'M-5 -3L-15 -12 M5 -3L16 -8 M0 16L-8 29 M0 16L11 25' : 'M-5 -3L-16 5 M5 -3L16 5 M0 16L-8 29 M0 16L8 29'}/></g>; }
function Tree({ x, y, scale = 1 }: {
    x: number;
    y: number;
    scale?: number;
}) { return <g transform={`translate(${x} ${y}) scale(${scale})`}><path d="M0 0V-72 M0-22L-28-49 M0-35L29-62 M0-51L-17-76 M0-15L35-35"/>{Array.from({ length: 22 }, (_, i) => { const a = (i * 137.5) * Math.PI / 180; const r = 8 + ((i * 7) % 32); return <ellipse key={i} cx={Math.cos(a) * r} cy={-55 + Math.sin(a) * r * .7} rx="2.8" ry="6" transform={`rotate(${i * 31} ${Math.cos(a) * r} ${-55 + Math.sin(a) * r * .7})`} fill="currentColor" stroke="none"/>; })}</g>; }
export function Landscape({ className = '' }: {
    className?: string;
}) { return <svg aria-hidden="true" className={className} viewBox="0 0 640 165" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinejoin="round" strokeLinecap="round"><g opacity=".58"><path d="M0 111L53 63 82 86 143 22 189 69 210 48 268 110 315 69 364 95 422 30 474 75 501 59 554 100 596 65 640 103"/>{Array.from({ length: 12 }, (_, i) => <path key={i} d={`M${103 + i * 5} ${65 - i * 2}l${15 + i * 2} ${24 + i * 2}`} opacity=".7"/>)}</g><path d="M277 104L320 72 339 78 363 59 398 63 430 105 M349 75V41H364V32H379V41H394V32H410V41H424V76 M365 75V58H379V75 M405 75V56H415V75 M386 32V12L410 17 386 24" fill="currentColor"/><path d="M363 53h7 M385 48h6 M400 49h6" stroke="#FAF6F0"/><circle cx="532" cy="26" r="12" fill="currentColor"/>{Array.from({ length: 12 }, (_, i) => <path key={i} d="M532 6V0" transform={`rotate(${i * 30} 532 26)`}/>)}<Tree x={57} y={141} scale={1.4}/><Tree x={258} y={141} scale={.65}/><Tree x={486} y={141} scale={.75}/><path d="M91 140V100L124 70 157 100V140ZM86 100h76 M113 140v-25h15v25 M101 100l23-30 23 30 M98 93h53 M107 84h34 M92 107h64"/>{[183, 218, 294, 445, 566, 605].map((x, i) => <Person key={x} x={x} y={111} pose={i % 2}/>)}<path d="M165 140h475M0 142h640M0 157h640"/>{Array.from({ length: 32 }, (_, i) => <path key={i} d={`M${i * 20} 154l10-8 10 8m-15 0 5-4 5 4`}/>)}</svg>; }
export function SubjectArt({ math }: {
    math: boolean;
}) { return <svg className="subject-art" viewBox="0 0 144 100" aria-hidden="true" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round">{math ? <><path d="M12 75V18L69 75ZM20 65V36L48 65Z M12 33h6 M12 43h6 M12 53h6 M12 63h6 M27 75v-5 M38 75v-5 M49 75v-5"/><path d="M71 74 97 19 122 74 M97 19V11 M90 38l14 0"/><circle cx="97" cy="17" r="5"/></> : <><ellipse cx="44" cy="40" rx="33" ry="11" transform="rotate(25 44 40)"/><ellipse cx="44" cy="40" rx="33" ry="11" transform="rotate(85 44 40)"/><ellipse cx="44" cy="40" rx="33" ry="11" transform="rotate(145 44 40)"/><circle cx="44" cy="40" r="4" fill="currentColor"/><path d="M76 18h12 M79 18v23L65 68h34L85 41V18 M72 55h20"/></>}<Tree x={133} y={92} scale={.6}/><Person x={112} y={66} pose={1}/></svg>; }
export function Diagram({ force = 10, mass = 2 }: {
    force?: number;
    mass?: number;
}) { return <svg className="diagram" role="img" aria-label={`${mass} kg; ${force} N`} viewBox="0 0 300 122"><path d="M15 105H285" stroke="#8D3B24"/><rect x="45" y="44" width="100" height="60" rx="6" fill="#E6DCCF" stroke="#8D3B24"/><text x="95" y="78" textAnchor="middle" fill="#2C2522">{mass} kg</text><path d="M145 72H259l-12 -9m12 9 -12 9" fill="none" stroke="#8D3B24" strokeWidth="3"/><text x="209" y="57" textAnchor="middle" fill="#8D3B24">{force} N</text></svg>; }
