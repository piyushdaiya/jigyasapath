/** Original, platform-neutral demo rules. No upstream implementation or student identity. */
import { lesson, type Lang, type Topic } from './logic.ts';
export const topics: Topic[] = ['linear', 'motion'];
export const revision = 'jp-original-r3-v1';
export const day = 86400000;
export type Rating = 'again' | 'hard' | 'good' | 'easy';
export type RecordState = {
    revision: string;
    completed: Topic[];
    step: Record<Topic, number>;
    attempts: Record<string, {
        correct: boolean;
        at: number;
    }>;
    reviews: Partial<Record<Topic, {
        due: number;
        interval: number;
        rating: Rating;
    }>>;
};
export const fresh = (): RecordState => ({ revision, completed: [], step: { linear: 0, motion: 0 }, attempts: {}, reviews: {} });
export type Question = {
    id: string;
    topic: Topic;
    prompt: string;
    options: string[];
    correct: number;
};
const rows: Record<Topic, [
    string,
    string,
    string[],
    number
][]> = {
    linear: [['2x + 3 = 11. x किती?', '2x + 3 = 11. x कितना है?', ['2', '3', '4', '5'], 2], ['3x = 15. x किती?', '3x = 15. x कितना है?', ['3', '5', '6', '12'], 1], ['x − 7 = 2. x किती?', 'x − 7 = 2. x कितना है?', ['9', '5', '−5', '14'], 0], ['4x = 24. x किती?', '4x = 24. x कितना है?', ['4', '8', '12', '6'], 3], ['x + 8 = 13. x किती?', 'x + 8 = 13. x कितना है?', ['21', '5', '6', '4'], 1]],
    motion: [['10 N / 2 kg: त्वरण किती?', '10 N / 2 kg: त्वरण कितना है?', ['2 m/s²', '5 m/s²', '10 m/s²', '20 m/s²'], 1], ['3 kg × 4 m/s²: बल किती?', '3 kg × 4 m/s²: बल कितना है?', ['12 N', '7 N', '4 N', '3 N'], 0], ['20 N / 5 kg: त्वरण किती?', '20 N / 5 kg: त्वरण कितना है?', ['2 m/s²', '5 m/s²', '4 m/s²', '25 m/s²'], 2], ['बल शून्य असल्यास परिणामी त्वरण?', 'परिणामी बल शून्य हो तो त्वरण?', ['1 m/s²', '9.8 m/s²', '5 m/s²', '0 m/s²'], 3], ['6 N / 2 kg: त्वरण किती?', '6 N / 2 kg: त्वरण कितना है?', ['3 m/s²', '8 m/s²', '12 m/s²', '4 m/s²'], 0]]
};
export function questions(lang: Lang, topic: Topic): Question[] { return rows[topic].map((r, i) => ({ id: `${topic}-${i}`, topic, prompt: r[lang === 'mr' ? 0 : 1], options: r[2].slice(), correct: r[3] })); }
export function graphCheck(nodes: {
    id: string;
    requires: string[];
}[]): string[] { const map = new Map(nodes.map(n => [n.id, n.requires])); if (map.size !== nodes.length || nodes.length > 200)
    throw Error('invalid graph'); const ordered: string[] = []; const ready = new Set<string>(); while (ordered.length < nodes.length) {
    const next = nodes.find(n => !ready.has(n.id) && n.requires.every(x => ready.has(x)));
    if (!next)
        throw Error('missing prerequisite or cycle');
    ready.add(next.id);
    ordered.push(next.id);
} return ordered; }
export const curriculum = topics.map(id => ({ id, requires: [] as string[], source: { kind: 'original-example', edition: revision, locator: id } }));
const validTime = (v: unknown): v is number => typeof v === 'number' && Number.isSafeInteger(v) && v >= 0 && v <= 8640000000000000;
export function restore(raw: string | null): RecordState { if (!raw || raw.length > 16000)
    return fresh(); try {
    const v = JSON.parse(raw);
    if (v.revision !== revision || !Array.isArray(v.completed) || !v.step || !v.attempts || !v.reviews)
        return fresh();
    const state = fresh();
    for (const topic of topics) {
        const step = v.step[topic];
        if (v.completed.includes(topic) && step === 2)
            state.completed.push(topic);
        if (Number.isInteger(step) && step >= 0 && step <= 2)
            state.step[topic] = step;
        const r = v.reviews[topic];
        if (r && validTime(r.due) && Number.isInteger(r.interval) && r.interval >= 0 && r.interval <= 180 && ['again', 'hard', 'good', 'easy'].includes(r.rating))
            state.reviews[topic] = { due: r.due, interval: r.interval, rating: r.rating };
        for (const q of questions('mr', topic)) {
            const a = v.attempts[q.id];
            if (a && typeof a.correct === 'boolean' && validTime(a.at))
                state.attempts[q.id] = { correct: a.correct, at: a.at };
        }
    }
    return state;
}
catch {
    return fresh();
} }
export function acknowledge(state: RecordState, topic: Topic): RecordState { const step = state.step[topic]; if (step < 2)
    return { ...state, step: { ...state.step, [topic]: step + 1 } }; return { ...state, completed: [...new Set([...state.completed, topic])] }; }
export function submit(state: RecordState, topic: Topic, answers: Record<string, number>, at: number): RecordState { const qs = questions('mr', topic); if (!validTime(at) || Object.keys(answers).length !== qs.length || qs.some(q => !Number.isInteger(answers[q.id]) || answers[q.id] < 0 || answers[q.id] >= q.options.length))
    throw Error('incomplete or invalid diagnostic'); const attempts = { ...state.attempts }; for (const q of qs) {
    const old = attempts[q.id];
    if (!old || at >= old.at)
        attempts[q.id] = { correct: answers[q.id] === q.correct, at };
} return { ...state, attempts }; }
/** Review intervals are independent demo choices, not a port of Vaachak's scheduler. */
export function review(state: RecordState, topic: Topic, rating: Rating, now: number): RecordState { const old = state.reviews[topic]; if (!validTime(now) || old && now < old.due)
    throw Error('review not due'); const previous = old?.interval || 0; const interval = rating === 'again' ? 0 : Math.min(180, Math.max(1, previous + ({ hard: 1, good: 2, easy: 4 }[rating]))); const due = now + (interval ? interval * day : 15 * 60000); if (!validTime(due))
    throw Error('invalid due'); return { ...state, reviews: { ...state.reviews, [topic]: { due, interval, rating } } }; }
export function evidence(state: RecordState, now: number) { const recent = Object.values(state.attempts).filter(a => a.at <= now && a.at >= now - 30 * day); return { completed: state.completed.length, total: topics.length, correct: recent.filter(a => a.correct).length, assessed: recent.length, due: topics.filter(t => !state.reviews[t] || state.reviews[t]!.due <= now).length }; }
export type Task = {
    kind: 'learn' | 'practice' | 'revise';
    topic: Topic;
    minutes: number;
};
export function plan(state: RecordState, minutes: number, now: number): Task[] { if (!Number.isInteger(minutes) || minutes < 5 || minutes > 60)
    throw Error('invalid time budget'); const candidates: Task[] = []; for (const topic of topics) {
    if (!state.reviews[topic] || state.reviews[topic]!.due <= now)
        candidates.push({ kind: 'revise', topic, minutes: 5 });
    if (!state.completed.includes(topic))
        candidates.push({ kind: 'learn', topic, minutes: 10 });
    const assessed = questions('mr', topic).every(q => state.attempts[q.id]?.correct && state.attempts[q.id].at >= now - 30 * day && state.attempts[q.id].at <= now);
    if (!assessed)
        candidates.push({ kind: 'practice', topic, minutes: 10 });
} const result: Task[] = []; for (const task of candidates) {
    if (task.minutes <= minutes) {
        result.push(task);
        minutes -= task.minutes;
    }
} return result; }
export function demoExplanation(lang: Lang, topic: Topic, mode: 'example' | 'simple' | 'hint') { const l = lesson(lang, topic); return mode === 'example' ? l.solution : mode === 'hint' ? l.hint : l.body; }
