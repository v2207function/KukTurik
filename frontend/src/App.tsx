import { useEffect, useState } from "react";

type Mode = "translit" | "old_turkic";
type Status = "ok" | "missing" | "rejected";
type Row = { source: string; harmony: string; rune: string; codes: string; note: string };
type Item = { word: string; status: Status; reason: string; runes: string; breakdown: Row[] };
type Result = { items: Item[]; rtlLine: string };

const MODES: Record<Mode, { label: string; hint: string }> = {
  translit: { label: "Транслитерация", hint: "Казахский → руны с проверкой чужих звуков" },
  old_turkic: { label: "Древнетюркский", hint: "Только слова из словаря" },
};
const STATUS: Record<Status, string> = { ok: "готово", missing: "нет в словаре", rejected: "отклонено" };

export default function App() {
  const [text, setText] = useState("");
  const [mode, setMode] = useState<Mode>("translit");
  const [data, setData] = useState<Result>({ items: [], rtlLine: "" });
  const [selected, setSelected] = useState<number | null>(null);
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    const controller = new AbortController();
    const timer = setTimeout(async () => {
      try {
        const res = await fetch("/api/convert", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ text, mode }),
          signal: controller.signal,
        });
        if (!res.ok) throw new Error(String(res.status));
        setData(await res.json());
      } catch {
        if (!controller.signal.aborted) {
          setData({ items: [], rtlLine: "" });
        }
      }
    }, 120);
    return () => {
      clearTimeout(timer);
      controller.abort();
    };
  }, [text, mode]);

  const item = selected === null ? undefined : data.items[selected];

  async function copy() {
    await navigator.clipboard.writeText(data.rtlLine);
    setCopied(true);
    setTimeout(() => setCopied(false), 1200);
  }

  return (
    <>
      <header className="sky">
        <div className="wrap">
          <h1>KukTurik</h1>
          <p>Қазақша жаз, көне түркі руналарымен оқы</p>
        </div>
      </header>

      <main className="wrap">
        <section className="panel">
          <div className="toolbar">
            <div className="mode-switch">
              {(Object.keys(MODES) as Mode[]).map((m) => (
                <button key={m} className={m === mode ? "mode-btn is-active" : "mode-btn"}
                  onClick={() => { setMode(m); setSelected(null); }}>
                  {MODES[m].label}
                </button>
              ))}
            </div>
            <span className="mode-hint">{MODES[mode].hint}</span>
          </div>
          <textarea rows={2} value={text} aria-label="Текст" placeholder="Мәтін жазыңыз"
            onChange={(e) => setText(e.target.value)} />
        </section>


        <section className="stone">
          <div className="banner" dir="rtl">{data.rtlLine}</div>
          <div className="stone-foot">
            <button id="copy-btn" onClick={copy}>{copied ? "Көшірілді!" : "Көшіру"}</button>
          </div>
        </section>

        <div className="grid">
          {data.items.map((it, i) => (
            <button key={i} onClick={() => setSelected(selected === i ? null : i)}
              className={`card is-${it.status}${selected === i ? " is-selected" : ""}`}>
              <span className="r" dir="rtl">{it.runes || "—"}</span>
              <span className="t">{it.word}</span>
              {it.status !== "ok" && <span className="status-note">{it.reason}</span>}
            </button>
          ))}
        </div>

        {item && (
          <section className="panel">
            <div className="inspector-head">
              <div>
                <strong id="insp-word">{item.word}</strong>
                <span className="badge">{STATUS[item.status]}</span>
              </div>
              <button id="insp-close" onClick={() => setSelected(null)}>Жабу</button>
            </div>
            <p className="inspector-reason">
              {item.reason ? `Причина / ключ: ${item.reason}` : "Разбор по правилам"}
            </p>
            <div className="letters">
              {item.breakdown.map((row, i) => (
                <div className="letter" key={i}>
                  <b>{row.source}</b>
                  <span className="inspector-rune">{row.rune || "—"}</span>
                  <span>{row.harmony}, {row.note}</span>
                  <small>{row.codes}</small>
                </div>
              ))}
            </div>
          </section>
        )}
      </main>
    </>
  );
}
