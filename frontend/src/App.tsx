import { useEffect, useRef, useState } from 'react';
import type { ReactNode } from 'react';
import {
  Activity, ArrowDownToLine, BarChart3, BookOpen, Check, CheckCheck, ChevronRight,
  CircleHelp, Clock3, Code2, Copy, FlaskConical, GitCompareArrows, Layers3,
  LoaderCircle, Menu, Pause, Play, RotateCcw, Search, Server, Settings2,
  ShieldCheck, SkipBack, SkipForward, Terminal, X,
} from 'lucide-react';
import {
  Bar, BarChart, CartesianGrid, Legend, Line, LineChart, ResponsiveContainer,
  Tooltip, XAxis, YAxis,
} from 'recharts';
import { ALGORITHMS, FAMILIES, api, apiUrl, apiDocsUrl, colorOf, familyName, milliseconds, nameOf, number } from './api';
import type { Algorithm, Comparison, Dataset, RunResult, TimingRow, Trace } from './api';

type View = 'playground' | 'compare' | 'experiments' | 'case';
const NAV = [
  { id: 'playground' as View, name: 'Matching playground', icon: Search, label: 'Try an algorithm on your own text' },
  { id: 'compare' as View, name: 'Live comparison', icon: GitCompareArrows, label: 'Same input. Three approaches.' },
  { id: 'experiments' as View, name: 'Experiment explorer', icon: BarChart3, label: 'Explore the original evidence' },
  { id: 'case' as View, name: 'Server-log case study', icon: Terminal, label: 'Put the algorithms to work' },
];
const PRESETS = [
  { name: 'Repeated prefix', text: 'ababcabcabababd', pattern: 'ababd' },
  { name: 'Overlapping matches', text: 'abababababa', pattern: 'aba' },
  { name: 'Adverse near match', text: 'aaaaaaaaaaaaaaaaaaaaaaaaaaaa', pattern: 'aaaaab' },
  { name: 'Log snippet', text: '12:04 INFO service ready\n12:05 ERROR 503 upstream unavailable\n12:06 INFO retry\n12:07 ERROR 503 upstream unavailable', pattern: 'ERROR 503' },
];
const DEFAULT_DATASET: Dataset = { family: 'random_sigma4', n: 25000, m: 20, outcome: 'successful', seed: 251 };
const errorText = (error: unknown) => error instanceof Error ? error.message : 'Something went wrong.';

function IconButton({ children, label, ...props }: { children: ReactNode; label: string } & React.ButtonHTMLAttributes<HTMLButtonElement>) {
  return <button className="icon-button" aria-label={label} title={label} {...props}>{children}</button>;
}
function Alert({ children }: { children: ReactNode }) { return <div className="alert" role="alert"><CircleHelp size={18} /><span>{children}</span></div>; }
function Tag({ children, tone = '' }: { children: ReactNode; tone?: string }) { return <span className={`tag ${tone}`}>{children}</span>; }
function Empty({ title, children, icon = <Activity size={28} /> }: { title: string; children: ReactNode; icon?: ReactNode }) {
  return <div className="empty"><div className="empty-icon">{icon}</div><h3>{title}</h3><p>{children}</p></div>;
}
function SectionHeading({ title, subtitle, action }: { title: string; subtitle?: string; action?: ReactNode }) {
  return <div className="section-heading"><div><h2>{title}</h2>{subtitle && <p>{subtitle}</p>}</div>{action}</div>;
}
function AlgorithmSelector({ selected, onChange, multiple = false, disabled = false }: { selected: Algorithm[]; onChange: (a: Algorithm[]) => void; multiple?: boolean; disabled?: boolean }) {
  return <div className="algorithm-options" role="group" aria-label="Choose algorithms">{ALGORITHMS.map(a => <button key={a.id} disabled={disabled} className={`algorithm-option ${selected.includes(a.id) ? 'selected' : ''}`} style={{ '--algorithm-color': a.color } as React.CSSProperties}
    onClick={() => multiple ? onChange(selected.includes(a.id) ? selected.filter(id => id !== a.id) : [...selected, a.id]) : onChange([a.id])} aria-pressed={selected.includes(a.id)}>
    <div className="algorithm-option-top"><span className="algorithm-glyph">{a.id === 'naive' ? 'n' : a.id === 'kmp' ? 'π' : '#'}</span><span className="selection-circle">{selected.includes(a.id) && <Check size={12} strokeWidth={3} />}</span></div>
    <strong>{a.name}</strong><span className="algorithm-desc">{a.description}</span><span className="complexity">{a.time}<span>worst-case</span></span>
  </button>)}</div>;
}
function PrimaryButton({ busy, children, ...props }: { busy?: boolean; children: ReactNode } & React.ButtonHTMLAttributes<HTMLButtonElement>) {
  return <button className="button primary" disabled={busy || props.disabled} {...props}>{busy ? <LoaderCircle size={17} className="spin" /> : <Play size={16} fill="currentColor" />} {children}</button>;
}
function downloadJson(value: unknown, filename: string) {
  const url = URL.createObjectURL(new Blob([JSON.stringify(value, null, 2)], { type: 'application/json' }));
  const anchor = document.createElement('a'); anchor.href = url; anchor.download = filename; anchor.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

function Highlight({ text, pattern, offsets }: { text: string; pattern: string; offsets?: number[] }) {
  const positions = offsets ?? (() => { const hits: number[] = []; let i = 0; while ((i = text.indexOf(pattern, i)) >= 0) { hits.push(i); i++; } return hits; })();
  const intervals: [number, number][] = [];
  for (const start of positions) {
    if (start >= text.length) break;
    const end = Math.min(text.length, start + pattern.length);
    const previous = intervals[intervals.length - 1];
    if (previous && start <= previous[1]) previous[1] = Math.max(end, previous[1]);
    else intervals.push([start, end]);
  }
  const parts: ReactNode[] = []; let cursor = 0;
  for (const [start, end] of intervals) { parts.push(text.slice(cursor, start)); parts.push(<mark key={start}>{text.slice(start, end)}</mark>); cursor = end; }
  parts.push(text.slice(cursor));
  return <>{parts}</>;
}

function Metrics({ result }: { result: RunResult }) {
  if (result.status !== 'completed') return <Alert>{result.reason}</Alert>;
  return <>
    <div className="metric-grid">
      <div><span>Matches found</span><strong>{number(result.match_count)}</strong><small>including overlaps</small></div>
      <div><span>Median runtime</span><strong>{milliseconds(result.runtime_ms)}<em> ms</em></strong><small>{result.repeats} repetition{result.repeats > 1 ? 's' : ''}, I/O excluded</small></div>
      <div><span>Character comparisons</span><strong>{result.metrics ? number(result.metrics.comparisons) : '—'}</strong><small>{result.metrics ? 'separate counting pass' : 'not counted for this input size'}</small></div>
      <div><span>Reference check</span><strong className="verified"><ShieldCheck size={24} /> Match</strong><small>checked against Python str.find</small></div>
    </div>
    {result.metrics?.spurious_hits != null && <div className="subtle-note">Hash candidates: {number(result.metrics.hash_hits ?? 0)}. Spurious hits rejected: <strong>{number(result.metrics.spurious_hits)}</strong>.</div>}
  </>;
}

function TracePlayer({ trace }: { trace: Trace }) {
  const [index, setIndex] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [speed, setSpeed] = useState(600);
  useEffect(() => { setIndex(0); setPlaying(false); }, [trace]);
  useEffect(() => {
    if (!playing) return;
    if (index >= trace.events.length - 1) { setPlaying(false); return; }
    const timer = setTimeout(() => setIndex(i => i + 1), speed);
    return () => clearTimeout(timer);
  }, [playing, index, trace, speed]);
  const event = trace.events[index];
  return <section className="panel trace-panel">
    <SectionHeading title="Follow the matching process" subtitle="Each step comes from a backend trace, verified against the original algorithm" action={<Tag>{index + 1} / {trace.events.length} steps</Tag>} />
    <div className="trace-stage" tabIndex={0} aria-label="Scrollable matching visualization">
      <div className="trace-rows" style={{ minWidth: Math.max(560, trace.text.length * 34 + 80) }}>
        <div className="character-row"><span className="row-caption">Text</span>{Array.from(trace.text).map((char, i) => <div key={i} className={`character ${event.text_index === i && event.kind !== 'done' ? event.kind === 'mismatch' ? 'mismatch' : 'active' : ''}`}><small>{i}</small><span>{char === ' ' ? '␣' : char === '\n' ? '↵' : char}</span></div>)}</div>
        <div className="character-row pattern-row"><span className="row-caption">Pattern</span><div className="alignment-space" style={{ width: Math.max(0, event.alignment) * 34 }} />{Array.from(trace.pattern).map((char, j) => <div key={j} className={`character ${event.pattern_index === j && event.kind !== 'done' ? event.kind === 'mismatch' ? 'mismatch' : 'active' : ''}`}><span>{char === ' ' ? '␣' : char}</span></div>)}</div>
      </div>
    </div>
    <div className="trace-description"><Tag tone={event.kind === 'mismatch' ? 'warning' : 'success'}>{event.kind.replace('_', ' ')}</Tag><span aria-live="polite">{event.message}</span></div>
    <div className="trace-controls"><div className="button-group">
      <IconButton label="Reset trace" onClick={() => { setIndex(0); setPlaying(false); }}><RotateCcw size={17} /></IconButton>
      <IconButton label="Previous step" disabled={index === 0} onClick={() => { setPlaying(false); setIndex(i => i - 1); }}><SkipBack size={17} /></IconButton>
      <button className="button primary small" onClick={() => { if (index === trace.events.length - 1) setIndex(0); setPlaying(!playing); }}>{playing ? <Pause size={16} /> : <Play size={16} />} {playing ? 'Pause' : 'Play trace'}</button>
      <IconButton label="Next step" disabled={index === trace.events.length - 1} onClick={() => { setPlaying(false); setIndex(i => i + 1); }}><SkipForward size={17} /></IconButton>
    </div><label className="speed">Speed <select value={speed} onChange={e => setSpeed(Number(e.target.value))}><option value={1000}>Slow</option><option value={600}>Normal</option><option value={180}>Fast</option></select></label></div>
    <input className="trace-scrubber" aria-label="Trace step" type="range" min={0} max={trace.events.length - 1} value={index} onChange={e => { setPlaying(false); setIndex(Number(e.target.value)); }} />
    {trace.prefix.length > 0 && <div className="prefix"><span>Prefix table π</span>{trace.prefix.map((n, i) => <span key={i} title={`Pattern index ${i}`}>{n}</span>)}</div>}
  </section>;
}

function Playground() {
  const [algorithm, setAlgorithm] = useState<Algorithm>('kmp');
  const [text, setText] = useState(PRESETS[0].text);
  const [pattern, setPattern] = useState(PRESETS[0].pattern);
  const [modulus, setModulus] = useState(13);
  const [result, setResult] = useState<Comparison | null>(null);
  const [trace, setTrace] = useState<Trace | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [fileName, setFileName] = useState('');
  const fileInput = useRef<HTMLInputElement>(null);
  function clear() { setResult(null); setTrace(null); setError(''); }
  async function run() {
    setBusy(true); clear();
    try {
      const response = await api<Comparison>('/run', { algorithm, text, pattern, repeats: 3, modulus });
      setResult(response);
      if (text.length <= 160 && pattern.length <= 32 && response.results[0].status === 'completed') setTrace(await api<Trace>('/trace', { algorithm, text, pattern, modulus }));
    } catch (e) { setError(errorText(e)); } finally { setBusy(false); }
  }
  return <>
    <div className="intro"><div className="eyebrow"><FlaskConical size={15} /> THE MATCHING LAB</div><h1>A closer look at every match<span>.</span></h1><p>Give an algorithm your text. See what it finds, how it works, and what it costs.</p></div>
    <section className="panel"><SectionHeading title="Choose your approach" subtitle="All three solve the same exact, case-sensitive matching problem" action={<Tag>Single-pattern search</Tag>} />
      <AlgorithmSelector selected={[algorithm]} onChange={a => { setAlgorithm(a[0]); clear(); }} disabled={busy} />
    </section>
    <section className="panel input-panel"><SectionHeading title="Set up your input" action={<button className="button ghost small" disabled={busy} onClick={() => fileInput.current?.click()}><ArrowDownToLine size={15} /> Load text file</button>} />
      <input ref={fileInput} className="visually-hidden" type="file" accept=".txt,.log,.csv" onChange={async e => { const file = e.target.files?.[0]; if (!file) return; if (file.size > 1_000_000) { setError('Use a text file smaller than 1 MB.'); return; } setText(await file.text()); setFileName(file.name); clear(); }} />
      <div className="preset-row"><span>Try a preset</span>{PRESETS.map(p => <button key={p.name} className={`preset ${text === p.text ? 'active-preset' : ''}`} disabled={busy} onClick={() => { setText(p.text); setPattern(p.pattern); setFileName(''); clear(); }}>{p.name}</button>)}</div>
      <label className="field"><span>Text to search <small>{number(text.length)} characters{fileName && ` / ${fileName}`}</small></span><textarea aria-label="Text to search" spellCheck={false} rows={5} value={text} disabled={busy} onChange={e => { setText(e.target.value); clear(); }} maxLength={1_000_000} /></label>
      <div className="input-footer"><label className="field pattern-field"><span>Pattern <small>case-sensitive</small></span><input aria-label="Pattern" value={pattern} maxLength={2000} disabled={busy} onChange={e => { setPattern(e.target.value); clear(); }} placeholder="What are you looking for?" /></label>
        {algorithm === 'rabin_karp' && <label className="field modulus-field"><span>Hash modulus</span><select value={modulus} disabled={busy} onChange={e => { setModulus(Number(e.target.value)); clear(); }}>{[2, 7, 13, 101, 1009, 1000000007].map(n => <option key={n} value={n}>{number(n)}</option>)}</select></label>}
        <PrimaryButton busy={busy} disabled={!pattern} onClick={run}>{busy ? 'Running algorithm…' : 'Run algorithm'}</PrimaryButton></div>
      {error && <Alert>{error}</Alert>}
    </section>
    <section className="panel"><SectionHeading title="Search results" subtitle={result ? `Live measurement from ${nameOf(result.results[0].algorithm)}` : 'Real execution, not simulated results'} action={result ? <button className="button ghost small" onClick={() => downloadJson(result, 'stringlab-search.json')}><ArrowDownToLine size={15} /> Export</button> : <Tag tone="neutral">Waiting for a run</Tag>} />
      {result ? <><Metrics result={result.results[0]} />{result.results[0].status === 'completed' && <div className="match-output"><div className="match-output-label"><span>Match positions <small>zero-based indices</small></span><span>{result.results[0].matches_truncated ? 'first 200 shown' : 'all positions'}</span></div><div className="offsets">{result.results[0].matches.length ? result.results[0].matches.map(i => <code key={i}>{number(i)}</code>) : <span className="muted">No occurrences of this pattern.</span>}</div><pre className="highlight-preview"><Highlight text={text.slice(0, 2000)} pattern={pattern} offsets={result.results[0].matches} />{text.length > 2000 && '\n… preview limited to 2,000 characters'}</pre></div>}</> : <Empty title="Your next discovery starts here">Choose an input and run an algorithm to reveal its matches and timing.</Empty>}
    </section>
    {trace && <TracePlayer trace={trace} />}
    {result && !trace && result.results[0].status === 'completed' && <p className="footnote">Use at most 160 text characters and 32 pattern characters to unlock the step-by-step trace.</p>}
  </>;
}

function DatasetFields({ dataset, setDataset, disabled = false }: { dataset: Dataset; setDataset: (d: Dataset) => void; disabled?: boolean }) {
  const change = (key: keyof Dataset, value: string | number) => setDataset({ ...dataset, [key]: value });
  return <div className="dataset-fields">
    <label className="field family-field"><span>Input family</span><select value={dataset.family} disabled={disabled} onChange={e => change('family', e.target.value)}>{FAMILIES.map(([id, name]) => <option key={id} value={id}>{name}</option>)}</select></label>
    <label className="field"><span>Text length n</span><input type="number" aria-label="Text length" min={1} max={1000000} value={dataset.n} disabled={disabled} onChange={e => change('n', Number(e.target.value))} /></label>
    <label className="field"><span>Pattern length m</span><input type="number" aria-label="Pattern length" min={1} max={2000} value={dataset.m} disabled={disabled} onChange={e => change('m', Number(e.target.value))} /></label>
    <label className="field"><span>Search outcome</span><select value={dataset.outcome} disabled={disabled} onChange={e => change('outcome', e.target.value)}><option value="successful">Successful</option><option value="unsuccessful">Unsuccessful</option></select></label>
    <label className="field"><span>Random seed</span><input type="number" min={0} max={4294967295} value={dataset.seed} disabled={disabled} onChange={e => change('seed', Number(e.target.value))} /></label>
  </div>;
}

function RuntimeChart({ results }: { results: RunResult[] }) {
  const completed = results.filter(r => r.status === 'completed');
  if (!completed.length) return null;
  return <div className="chart" role="img" aria-label="Median runtime comparison in milliseconds"><ResponsiveContainer width="100%" height={250}>
    <BarChart data={completed.map(r => ({ name: nameOf(r.algorithm), runtime: r.runtime_ms, fill: colorOf(r.algorithm) }))} layout="vertical" margin={{ top: 16, right: 35, left: 15, bottom: 10 }} barSize={27}>
      <CartesianGrid horizontal={false} stroke="#e6ebe8" /><XAxis type="number" unit=" ms" tickLine={false} axisLine={false} tick={{ fontSize: 12, fill: '#728079' }} /><YAxis type="category" dataKey="name" width={95} tickLine={false} axisLine={false} tick={{ fontSize: 14, fill: '#3c5047' }} />
      <Tooltip formatter={value => [`${milliseconds(Number(value))} ms`, 'Median runtime']} cursor={{ fill: '#f0f5f2' }} /><Bar dataKey="runtime" radius={[0, 5, 5, 0]} />
    </BarChart></ResponsiveContainer></div>;
}

function ResultsTable({ results, showDiagnostics = true }: { results: RunResult[]; showDiagnostics?: boolean }) {
  return <div className="table-scroll"><table className="results-table"><thead><tr><th>Algorithm</th><th>Runtime</th><th>Matches</th>{showDiagnostics && <><th>Comparisons</th><th>Peak allocation</th></>}<th>Validation</th></tr></thead><tbody>{results.map(r => <tr key={r.algorithm}>
    <td><span className="legend-dot" style={{ background: colorOf(r.algorithm) }} />{nameOf(r.algorithm)}</td>{r.status === 'completed' ? <><td>{milliseconds(r.runtime_ms)} <small>ms</small></td><td>{number(r.match_count)}</td>{showDiagnostics && <><td>{r.metrics ? number(r.metrics.comparisons) : 'Not counted'}</td><td>{r.peak_memory_bytes == null ? 'Not measured' : `${(r.peak_memory_bytes / 1024).toFixed(2)} KiB`}</td></>}<td><span className="validation"><CheckCheck size={16} /> Verified</span></td></> : <td colSpan={showDiagnostics ? 5 : 3}><span className="row-error"><strong>{r.status}</strong> {r.reason}</span></td>}
  </tr>)}</tbody></table></div>;
}

function ComparisonView() {
  const [selected, setSelected] = useState<Algorithm[]>(['naive', 'rabin_karp', 'kmp']);
  const [dataset, setDataset] = useState<Dataset>(DEFAULT_DATASET);
  const [repeats, setRepeats] = useState(3);
  const [modulus, setModulus] = useState(1000000007);
  const [memory, setMemory] = useState(false);
  const [result, setResult] = useState<Comparison | null>(null);
  const [history, setHistory] = useState<{ label: string; result: Comparison }[]>([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [custom, setCustom] = useState(false);
  const [text, setText] = useState('a'.repeat(1000));
  const [pattern, setPattern] = useState('aaaaab');
  async function run() {
    setBusy(true); setError(''); setResult(null);
    try {
      const response = await api<Comparison>('/compare', { algorithms: selected, ...(custom ? { text, pattern } : { dataset }), repeats, modulus, measure_memory: memory });
      setResult(response);
      setHistory(previous => [{ label: custom ? 'Custom text' : familyName(dataset.family), result: response }, ...previous].slice(0, 8));
    } catch (e) { setError(errorText(e)); } finally { setBusy(false); }
  }
  return <>
    <div className="intro"><div className="eyebrow"><GitCompareArrows size={15} /> LIVE BENCHMARK</div><h1>Same input. Different approaches<span>.</span></h1><p>Set the conditions, run a fair comparison, and find out where each algorithm shines.</p></div>
    <section className="panel"><SectionHeading title="Build a comparison" subtitle="Algorithms run sequentially on identical input, with I/O and counting excluded" action={<Tag tone="success"><Activity size={12} /> Live execution</Tag>} />
      <AlgorithmSelector selected={selected} onChange={setSelected} multiple disabled={busy} />
      <div className="comparison-presets"><span>Quick setup</span><button disabled={busy} onClick={() => { setCustom(false); setDataset({ ...DEFAULT_DATASET, family: 'natural_english' }); }}>Ordinary text</button><button disabled={busy} onClick={() => { setCustom(false); setDataset({ ...DEFAULT_DATASET, family: 'adverse_unary', n: 10000, m: 100, outcome: 'unsuccessful' }); }}>Adverse near match</button><button disabled={busy} onClick={() => { setCustom(false); setDataset({ ...DEFAULT_DATASET, family: 'adverse_unary', n: 10000, m: 100 }); }}>All-match stress</button></div>
      <div className="tabs small-tabs"><button disabled={busy} className={!custom ? 'active' : ''} onClick={() => setCustom(false)}>Generated dataset</button><button disabled={busy} className={custom ? 'active' : ''} onClick={() => setCustom(true)}>Custom text</button></div>
      {custom ? <div className="custom-compare"><label className="field"><span>Text</span><textarea rows={3} value={text} maxLength={1000000} disabled={busy} onChange={e => setText(e.target.value)} /></label><label className="field"><span>Pattern</span><input value={pattern} disabled={busy} maxLength={2000} onChange={e => setPattern(e.target.value)} /></label></div> : <DatasetFields dataset={dataset} setDataset={setDataset} disabled={busy} />}
      <div className="run-toolbar"><div className="run-options"><label>Repetitions <select value={repeats} disabled={busy} onChange={e => setRepeats(Number(e.target.value))}>{[1, 3, 5, 7].map(n => <option key={n} value={n}>{n}</option>)}</select></label><label>RK modulus <select value={modulus} disabled={busy} onChange={e => setModulus(Number(e.target.value))}>{[7, 13, 101, 1000000007].map(n => <option key={n} value={n}>{number(n)}</option>)}</select></label><label className="check"><input type="checkbox" checked={memory} disabled={busy} onChange={e => setMemory(e.target.checked)} />Measure memory</label></div><PrimaryButton busy={busy} disabled={!selected.length || (custom && !pattern)} onClick={run}>{busy ? 'Comparing algorithms…' : 'Run comparison'}</PrimaryButton></div>
      <p className="footnote"><ShieldCheck size={14} />Runs stop after 12 seconds per algorithm. Large quadratic workloads are skipped, while eligible algorithms continue.</p>
      {error && <Alert>{error}</Alert>}
    </section>
    <section className="panel"><SectionHeading title="The results, side by side" subtitle={result ? `${number(result.text_length)} characters / pattern length ${result.pattern_length} / ${result.environment.system}, Python ${result.environment.python}` : 'Your live results will appear here'} action={result && <button className="button ghost small" onClick={() => downloadJson(result, 'stringlab-comparison.json')}><ArrowDownToLine size={15} /> Export JSON</button>} />
      {result ? <>{result.fastest && <div className="winner"><span className="winner-icon"><Activity size={20} /></span><div><strong>{nameOf(result.fastest)} was fastest in this run</strong><span>Runtime depends on the input and this machine. Small timing differences may be noise.</span></div></div>}<RuntimeChart results={result.results} /><ResultsTable results={result.results} /><p className="footnote">Counters come from a separate pass through the actual implementation and are omitted for large inputs. Peak allocations include the returned match list.</p></> : <Empty title="Let the input decide" icon={<GitCompareArrows size={28} />}>Try English prose, then an adverse near match. Watch how the relative performance changes.</Empty>}
    </section>
    {history.length > 0 && <section className="panel"><SectionHeading title="This session" subtitle="Keep your last eight comparisons within reach" action={<button className="button ghost small" onClick={() => setHistory([])}>Clear history</button>} /><div className="history-list">{history.map((item, i) => <button key={i} className="history-item" onClick={() => setResult(item.result)}><div><strong>{item.label}</strong><span>n = {number(item.result.text_length)}, m = {item.result.pattern_length}</span></div><div>{item.result.fastest ? `${nameOf(item.result.fastest)} fastest` : 'No completed runs'}<ChevronRight size={15} /></div></button>)}</div></section>}
  </>;
}

type Evidence = { source: string; rows: TimingRow[]; environment: { cpu_model: string; python_version: string; os: string; seed: number }; notes: string[] };
type CollisionRow = { family: string; n: number; m: number; modulus_q: number; spurious_hits: number; median_time_ms: number };
type MemoryRow = { n: number; m: number; algorithm: Algorithm; peak_memory_bytes: number };

function Experiments() {
  const [data, setData] = useState<Evidence | null>(null);
  const [collisions, setCollisions] = useState<CollisionRow[]>([]);
  const [memory, setMemory] = useState<MemoryRow[]>([]);
  const [tab, setTab] = useState('runtime');
  const [family, setFamily] = useState('natural_english');
  const [outcome, setOutcome] = useState('successful');
  const [experiment, setExperiment] = useState('scale_n');
  const [error, setError] = useState('');
  useEffect(() => { let active = true; Promise.all([api<Evidence>('/experiments'), api<{ rows: CollisionRow[] }>('/experiments/collisions'), api<{ rows: MemoryRow[] }>('/experiments/memory')]).then(([e, c, m]) => { if (active) { setData(e); setCollisions(c.rows); setMemory(m.rows); } }).catch(e => { if (active) setError(errorText(e)); }); return () => { active = false; }; }, []);
  const filtered = data?.rows.filter(r => r.family === family && r.outcome === outcome && r.experiment === experiment) ?? [];
  const xs = Array.from(new Set(filtered.map(r => experiment === 'scale_n' ? r.n : r.m))).sort((a, b) => a - b);
  const chartData = xs.map(x => Object.fromEntries([['x', x], ...ALGORITHMS.map(a => [a.id, filtered.find(r => r.algorithm === a.id && (experiment === 'scale_n' ? r.n : r.m) === x)?.median_time_ms ?? null]) ]));
  const collisionData = collisions.filter(r => r.family === 'natural_english' && r.m === 20).map(r => ({ q: r.modulus_q === 1000000007 ? '10⁹+7' : String(r.modulus_q), hits: r.spurious_hits }));
  const memoryData = Array.from(new Set(memory.map(r => r.m))).sort((a, b) => a - b).map(m => Object.fromEntries([['m', String(m)], ...ALGORITHMS.map(a => [a.id, (memory.find(r => r.m === m && r.algorithm === a.id)?.peak_memory_bytes ?? 0) / 1024]) ]));
  return <>
    <div className="intro"><div className="eyebrow"><BarChart3 size={15} /> EXPERIMENT EXPLORER</div><h1>The evidence behind the algorithms<span>.</span></h1><p>Explore the original controlled measurements. Change the view, not the evidence.</p></div>
    {error && <Alert>{error}</Alert>}
    <section className="panel"><SectionHeading title="Original project benchmarks" subtitle="Recorded on the original WSL2 machine. These are not current live measurements" action={<Tag tone="purple">Recorded evidence</Tag>} />
      <div className="tabs"><button className={tab === 'runtime' ? 'active' : ''} onClick={() => setTab('runtime')}>Runtime scaling</button><button className={tab === 'collisions' ? 'active' : ''} onClick={() => setTab('collisions')}>Hash collisions</button><button className={tab === 'memory' ? 'active' : ''} onClick={() => setTab('memory')}>Memory usage</button></div>
      {!data ? <Empty title={error ? 'Evidence could not load' : 'Loading the evidence…'} icon={<LoaderCircle className={error ? '' : 'spin'} size={28} />}>The source is the original raw result files in this project.</Empty> : <>
        {tab === 'runtime' && <><div className="experiment-filters"><label className="field"><span>Input family</span><select value={family} onChange={e => setFamily(e.target.value)}>{FAMILIES.filter(([id]) => experiment !== 'scale_m' || id !== 'random_sigma4').map(([id, name]) => <option key={id} value={id}>{name}</option>)}</select></label><label className="field"><span>Vary</span><select value={experiment} onChange={e => { setExperiment(e.target.value); if (e.target.value === 'scale_m' && family === 'random_sigma4') setFamily('random_sigma2'); }}><option value="scale_n">Text length n</option><option value="scale_m">Pattern length m</option></select></label><label className="field"><span>Search outcome</span><select value={outcome} onChange={e => setOutcome(e.target.value)}><option value="successful">Successful</option><option value="unsuccessful">Unsuccessful</option></select></label></div><div className="chart-heading"><strong>{familyName(family)}</strong><span>Median runtime (ms), lower is better</span></div>
          <div className="chart tall"><ResponsiveContainer width="100%" height={330}><LineChart data={chartData} margin={{ top: 15, right: 25, bottom: 15, left: 15 }}><CartesianGrid stroke="#e6ebe8" strokeDasharray="3 3" /><XAxis dataKey="x" tickFormatter={v => Number(v) >= 1000 ? `${Number(v) / 1000}k` : String(v)} tick={{ fontSize: 12 }} label={{ value: experiment === 'scale_n' ? 'Text length n (characters)' : 'Pattern length m (characters)', position: 'insideBottom', offset: -12, fontSize: 12 }} /><YAxis tick={{ fontSize: 12 }} tickFormatter={v => `${v}`} width={65} /><Tooltip formatter={(v, key) => [`${Number(v).toFixed(3)} ms`, nameOf(String(key))]} labelFormatter={v => `${experiment === 'scale_n' ? 'n' : 'm'} = ${number(Number(v))}`} /><Legend verticalAlign="top" height={35} formatter={value => nameOf(value)} />{ALGORITHMS.map(a => <Line key={a.id} type="linear" dataKey={a.id} stroke={a.color} strokeWidth={2.5} dot={{ r: 4 }} activeDot={{ r: 6 }} connectNulls={false} />)}</LineChart></ResponsiveContainer></div>
          <p className="chart-caption">{experiment === 'scale_n' ? 'Five text sizes, with pattern length fixed at 20.' : 'Four pattern lengths, with text length fixed at 100,000.'} Lines connect measured configurations; the horizontal scale is categorical.</p>
          <div className="table-scroll"><table className="results-table"><thead><tr><th>Algorithm</th><th>n</th><th>m</th><th>Median (ms)</th><th>Min–max (ms)</th><th>Runs</th></tr></thead><tbody>{filtered.map(r => <tr key={`${r.algorithm}-${r.n}-${r.m}`}><td><span className="legend-dot" style={{ background: colorOf(r.algorithm) }} />{nameOf(r.algorithm)}</td><td>{number(r.n)}</td><td>{r.m}</td><td>{milliseconds(r.median_time_ms)}</td><td>{milliseconds(r.min_time_ms)} – {milliseconds(r.max_time_ms)}</td><td>{r.repeats_done}</td></tr>)}</tbody></table></div>
        </>}
        {tab === 'collisions' && <><div className="chart-heading"><strong>Smaller moduli create more hash candidates</strong><span>English prose, n = 100,000 and m = 20</span></div><div className="chart tall"><ResponsiveContainer width="100%" height={330}><LineChart data={collisionData} margin={{ top: 20, right: 30, bottom: 15, left: 20 }}><CartesianGrid stroke="#e6ebe8" strokeDasharray="3 3" /><XAxis dataKey="q" tick={{ fontSize: 12 }} label={{ value: 'Hash modulus q (categorical)', position: 'insideBottom', offset: -12, fontSize: 12 }} /><YAxis tick={{ fontSize: 12 }} width={65} /><Tooltip formatter={v => [number(Number(v)), 'Spurious hits rejected']} /><Line type="linear" dataKey="hits" stroke="#8f71d1" strokeWidth={3} dot={{ r: 5 }} /></LineChart></ResponsiveContainer></div><p className="chart-caption">Explicit character verification rejects every spurious hit in these runs. Zero observed collisions at the large prime is not a guarantee for arbitrary inputs.</p><div className="table-scroll"><table className="results-table"><thead><tr><th>Modulus q</th><th>Spurious hits</th><th>Runtime (ms)</th></tr></thead><tbody>{collisions.filter(r => r.family === 'natural_english' && r.m === 20).map(r => <tr key={r.modulus_q}><td>{number(r.modulus_q)}</td><td>{number(r.spurious_hits)}</td><td>{milliseconds(r.median_time_ms)}</td></tr>)}</tbody></table></div></>}
        {tab === 'memory' && <><div className="chart-heading"><strong>KMP trades prefix memory for predictable runtime</strong><span>Peak auxiliary allocation (KiB), n = 100,000, no output matches</span></div><div className="chart tall"><ResponsiveContainer width="100%" height={330}><LineChart data={memoryData} margin={{ top: 15, right: 25, bottom: 15, left: 15 }}><CartesianGrid stroke="#e6ebe8" strokeDasharray="3 3" /><XAxis dataKey="m" tick={{ fontSize: 12 }} label={{ value: 'Pattern length m (categorical)', position: 'insideBottom', offset: -12, fontSize: 12 }} /><YAxis tick={{ fontSize: 12 }} /><Tooltip formatter={(v, key) => [`${Number(v).toFixed(3)} KiB`, nameOf(String(key))]} /><Legend verticalAlign="top" height={35} formatter={value => nameOf(value)} />{ALGORITHMS.map(a => <Line key={a.id} type="linear" dataKey={a.id} stroke={a.color} strokeWidth={2.5} dot={{ r: 4 }} />)}</LineChart></ResponsiveContainer></div><p className="chart-caption">At m = 20,000, KMP peaks at 773.4 KiB. Naïve and Rabin–Karp stay below 400 bytes. Memory tracing runs separately from timing.</p></>}
        <div className="evidence-footer"><span><ShieldCheck size={16} />Original raw measurements</span><a className="button ghost small" href={apiUrl(`/experiments/download/${tab === 'runtime' ? 'timing' : tab}`)} download><ArrowDownToLine size={15} /> Download CSV</a></div>
      </>}
    </section>
    {data && <section className="panel environment-panel"><SectionHeading title="Reproducibility notes" /><div className="environment-grid"><div><span>Processor</span><strong>{data.environment.cpu_model.replace('(R)', '').replace('(TM)', '')}</strong></div><div><span>Interpreter</span><strong>CPython {data.environment.python_version}</strong></div><div><span>Random seed</span><strong>{data.environment.seed}</strong></div><div><span>Timing</span><strong>perf_counter_ns</strong></div></div><div className="method-notes">{data.notes.map(note => <p key={note}>{note}</p>)}</div></section>}
  </>;
}

type CaseData = { num_lines: number; total_bytes: number; signatures: { pattern: string; expected_count: number }[]; excerpt: string };
type CaseResult = { signature: string; results: RunResult[]; expected_count: number; text_length: number; samples: { offset: number; line_number: number; text: string }[]; note: string };
function CaseStudy() {
  const [data, setData] = useState<CaseData | null>(null);
  const [signature, setSignature] = useState('ERROR 503');
  const [selected, setSelected] = useState<Algorithm[]>(['kmp']);
  const [result, setResult] = useState<CaseResult | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  useEffect(() => { let active = true; api<CaseData>('/case-study').then(d => { if (active) setData(d); }).catch(e => { if (active) setError(errorText(e)); }); return () => { active = false; }; }, []);
  async function run() {
    setBusy(true); setError(''); setResult(null);
    try { setResult(await api<CaseResult>('/case-study/run', { signature, algorithms: selected, repeats: 1 })); }
    catch (e) { setError(errorText(e)); } finally { setBusy(false); }
  }
  return <>
    <div className="intro"><div className="eyebrow"><Terminal size={15} /> THE CASE STUDY</div><h1>Find the signal in 50,000 lines<span>.</span></h1><p>Scan a realistically constructed server log for exact incident signatures and verify the positions.</p></div>
    <div className="case-banner"><div className="case-icon"><Server size={34} /></div><div><strong>Server reliability & security log</strong><p>50,000 records. Four planted signatures. Ground truth for every match.</p></div><Tag tone="success">Deterministic dataset</Tag></div>
    <section className="panel"><SectionHeading title="Search the full log" subtitle="Each live run uses the original 4.26 MB input, not the short preview" />
      <AlgorithmSelector selected={selected} onChange={a => { setSelected(a); setResult(null); }} multiple disabled={busy} />
      <div className="case-run-row"><label className="field"><span>Incident signature</span><select value={signature} disabled={busy} onChange={e => { setSignature(e.target.value); setResult(null); }}>{(data?.signatures ?? [{ pattern: 'ERROR 503', expected_count: 47 }]).map(s => <option key={s.pattern} value={s.pattern}>{s.pattern}</option>)}</select></label><div className="expected-count"><span>Planted count</span><strong>{data?.signatures.find(s => s.pattern === signature)?.expected_count ?? '—'}</strong></div><PrimaryButton busy={busy} disabled={!data || !selected.length} onClick={run}>{busy ? 'Scanning 50,000 lines…' : 'Search server log'}</PrimaryButton></div>
      {error && <Alert>{error}</Alert>}
    </section>
    {result && <section className="panel"><SectionHeading title="Live search results" subtitle={`Exact signature: ${result.signature}`} action={<button className="button ghost small" onClick={() => downloadJson(result, 'stringlab-log-search.json')}><ArrowDownToLine size={15} /> Export</button>} />
      {result.results.some(r => r.status === 'completed') && <div className="winner"><ShieldCheck size={23} /><div><strong>{result.results.every(r => r.status === 'completed' && r.ground_truth_validated) ? 'All selected algorithms agree with the planted positions' : 'Completed runs checked against the planted positions'}</strong><span>Matches include exact offsets and line numbers, not just the count.</span></div></div>}<ResultsTable results={result.results} showDiagnostics={false} /><RuntimeChart results={result.results} /><p className="footnote">{result.note} Comparison counting and memory tracing are omitted for this full-log demo. Use Live comparison with smaller inputs to explore those metrics.</p>
      {result.results.some(r => r.status === 'completed') && <><h3 className="log-heading">Matching records <small>first {result.samples.length} shown</small></h3><div className="log-view">{result.samples.map(line => <div className="log-line" key={line.offset}><span className="line-number">{line.line_number}</span><code><Highlight text={line.text} pattern={signature} /></code><span className="byte-offset">byte {number(line.offset)}</span></div>)}</div></>}
    </section>}
    {data && <section className="panel"><SectionHeading title="A hand-checkable window" subtitle="Original lines 101–130, with one of each signature planted in the excerpt" action={<Tag>30-line excerpt</Tag>} /><pre className="log-excerpt"><Highlight text={data.excerpt} pattern={signature} /></pre></section>}
  </>;
}

export default function App() {
  const [view, setView] = useState<View>('playground');
  const [status, setStatus] = useState<'checking' | 'online' | 'offline'>('checking');
  const [menu, setMenu] = useState(false);
  const [about, setAbout] = useState(false);
  useEffect(() => {
    let active = true;
    const check = () => api('/health').then(() => { if (active) setStatus('online'); }).catch(() => { if (active) setStatus('offline'); });
    check(); const interval = setInterval(check, 15000);
    return () => { active = false; clearInterval(interval); };
  }, []);
  return <div className="app-shell">
    <aside className={`sidebar ${menu ? 'sidebar-open' : ''}`}><a className="brand" href="#" onClick={e => { e.preventDefault(); setView('playground'); }}><span className="brand-mark"><span /> <span /> <span /></span><span>string<span className="brand-light">lab</span><small>ALGORITHM WORKBENCH</small></span></a>
      <div className="sidebar-project"><span>CS-251 / DESIGN & ANALYSIS</span><strong>Exact string matching</strong><small>Group 04, Topic T6</small></div>
      <div className="nav-label">WORKSPACE</div><nav aria-label="Main navigation">{NAV.map(item => <button key={item.id} className={view === item.id ? 'nav-active' : ''} onClick={() => { setView(item.id); setMenu(false); window.scrollTo({ top: 0 }); }}><item.icon size={19} /><span>{item.name}</span>{view === item.id && <span className="nav-indicator" />}</button>)}</nav>
      <div className="sidebar-bottom"><div className="sidebar-note"><Layers3 size={22} /><strong>Three algorithms.<br />One question.</strong><p>Which approach works best under which conditions?</p></div><button className="sidebar-about" onClick={() => setAbout(true)}><BookOpen size={17} /> About this project</button><div className="institution">NUST SEECS <span>FALL 2026</span></div></div>
    </aside>
    {menu && <button className="sidebar-overlay" aria-label="Close navigation" onClick={() => setMenu(false)} />}
    <div className="main-shell"><header className="topbar"><div className="breadcrumb"><IconButton label="Open navigation" className="icon-button mobile-menu" onClick={() => setMenu(!menu)}><Menu size={20} /></IconButton><span>Workspace</span><ChevronRight size={14} /><strong>{NAV.find(n => n.id === view)?.name}</strong></div><div className="topbar-actions"><span className={`api-status ${status}`}><span />{status === 'online' ? 'Backend connected' : status === 'offline' ? 'Backend offline' : 'Connecting…'}</span><a href={apiDocsUrl} target="_blank" rel="noreferrer" className="docs-link"><Code2 size={16} /> API docs</a><span className="avatar" title="Group 04">04</span></div></header>
      <main>{status === 'offline' && <Alert>The API is unavailable or waking up. Wait a moment, then refresh to reconnect.</Alert>}
        <div style={{ display: view === 'playground' ? undefined : 'none' }}><Playground /></div>
        <div style={{ display: view === 'compare' ? undefined : 'none' }}><ComparisonView /></div>
        {view === 'experiments' && <Experiments />}{view === 'case' && <CaseStudy />}
        <footer className="page-footer"><span>CS-251 Semester Project <span className="footer-divider">/</span> Group 04</span><span>Built to make the comparison visible.</span></footer>
      </main>
    </div>
    {about && <div className="modal-backdrop" onClick={() => setAbout(false)}><section className="about-modal" role="dialog" aria-modal="true" aria-label="About StringLab" onClick={e => e.stopPropagation()}><IconButton label="Close about" onClick={() => setAbout(false)}><X size={20} /></IconButton><div className="eyebrow">NUST SEECS / FALL 2026</div><h2>Exact string matching</h2><p>A live companion to Group 04’s Design and Analysis of Algorithms project.</p><dl><dt>Syed Danish Abbas</dt><dd>463657 / Coordinator, Naïve, CLI and tests</dd><dt>Muhammad Waleed Younas</dt><dd>461215 / Rabin–Karp, collisions and case study</dd><dt>Muhammad Ahmad</dt><dd>479599 / KMP, experiments and reproducibility</dd></dl><p>Instructor: Dr. Adnan Rashid</p><div className="about-note">The Python backend imports the original implementations. Live results and the recorded project evidence are kept separate.</div></section></div>}
  </div>;
}
