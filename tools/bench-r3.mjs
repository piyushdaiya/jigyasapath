import { performance } from 'node:perf_hooks';
import { fresh, questions, submit, evidence, plan, review } from '../apps/web/src/learning.ts';
const now = 1700000000000;
const keys = Object.fromEntries(questions('mr', 'linear').map(q => [q.id, q.correct]));
const elapsed = [];
for (let i = 0; i < 10000; i++) {
    const t = performance.now();
    const s = review(submit(fresh(), 'linear', keys, now), 'motion', 'good', now);
    if (evidence(s, now).correct !== 5 || plan(s, 30, now).reduce((sum, x) => sum + x.minutes, 0) > 30)
        throw Error('invalid outcome');
    elapsed.push(performance.now() - t);
}
elapsed.sort((a, b) => a - b);
const p95 = elapsed[Math.floor(.95 * (elapsed.length - 1))];
console.log(JSON.stringify({ mode: 'in-process-deterministic-learning-only', samples: elapsed.length, p50_ms: elapsed[4999], p95_ms: p95, budget_ms: 10 }));
if (p95 > 10)
    throw Error('provisional performance budget exceeded');
