import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { ArrowLeft } from "lucide-react";
import api from "@/lib/api";
import "@/styles/legal-report.css";
import { fmt, LABEL, REPORT_NAME } from "@/components/legalreport/useLegalReport";
import { CatPill, TopicStrip } from "@/components/legalreport/TopicStrip";
import { ExhibitAGuide } from "@/components/legalreport/ExhibitAGuide";

// The detailed record (Parts 1–5) kept in the app for the Court and both parties — never released as the main report.
export default function LegalRecord() {
  const { id } = useParams();
  const [d, setD] = useState(null);
  const [err, setErr] = useState("");
  useEffect(() => { api.get(`/joint/reports/${id}/legal-record`).then((r) => setD(r.data)).catch((e) => setErr(e?.response?.data?.detail || "Not available")); }, [id]);
  if (err) return <div className="lr"><div className="record"><div className="sheet"><div className="flash" data-testid="record-error">{err}</div></div></div></div>;
  if (!d) return <div className="lr" data-testid="record-loading" />;
  if (!d.available) return <div className="lr"><div className="record"><div className="sheet" data-testid="record-unavailable"><p>The detailed record opens once the appointed professional releases the {REPORT_NAME}.</p><Link to={`/joint/${id}`} className="btn ghost">Back to the case</Link></div></div></div>;
  const ans = (row) => (row?.missing === "not_included" ? "Not included" : row?.missing === "no_answer" ? "No answer given" : row?.answer || "—");
  return (
    <div className="lr" data-testid="legal-record-page">
      <header className="app"><div><h1>{REPORT_NAME} · Detailed record</h1><div className="sub">{d.name} · {d.status === "draft" ? "Draft" : "Final"}, version {d.version}{d.finalized_at ? ` · ${fmt(d.finalized_at)}` : ""}</div></div>
        <div className="inline"><ExhibitAGuide variant="hb" /><Link to={`/joint/${id}`} className="hb ghost" data-testid="record-back"><ArrowLeft size={14} /> Case</Link></div></header>
      <div className="record">
        <div className="sheet"><p className="small">Parts 1 and 2 are what each parent reported and how the answers compare; they are not findings. Parts 3–5 are the appointed professional's findings, options and open issues as released. Parent A is listed first by fixed rule.</p></div>
        <div className="sheet" data-testid="record-part1">
          <h1>Part 1 · Parental statements</h1>
          {["a", "b"].map((r) => (
            <div key={r}><h2>{d.parents[r.toUpperCase()]?.name} ({LABEL[r]})</h2>
              <table><thead><tr><th style={{ width: "28%" }}>Topic</th><th>What {LABEL[r]} reports</th></tr></thead>
                <tbody>{d.part1.topics.map((t) => <tr key={t.key}><td><b>{t.label}</b><br /><span className="small">{t.question}</span></td><td>{ans(d.part1[r]?.[t.key]?.[0])}</td></tr>)}</tbody></table></div>
          ))}
        </div>
        <div className="sheet" data-testid="record-part2">
          <h1>Part 2 · Where the parents align and differ</h1>
          <TopicStrip topics={d.part2.map((r) => ({ key: r.key, label: r.topic, cat: r.cat, category: r.category }))} testId="record-topic-strip" />
          <table><thead><tr><th style={{ width: "26%" }}>Topic</th><th style={{ width: "18%" }}>Category</th><th>Summary</th></tr></thead>
            <tbody>{d.part2.map((r) => <tr key={r.key}><td>{r.topic}</td><td><CatPill cat={r.cat} label={r.category} />{r.confirmed ? <><br /><span className="small">Confirmed by professional</span></> : null}</td><td>{r.summary}</td></tr>)}</tbody></table>
        </div>
        <div className="sheet" data-testid="record-part3">
          <h1>Part 3 · Professional findings</h1>
          {[["obs", "Observations"], ["con", "Conclusions"], ["safety", "Safety and protective concerns"], ["limits", "Limits"], ["child", "The child"]].map(([k, t]) => <div key={k}><h2>{t}</h2><p>{d.part3[k] || "—"}</p></div>)}
        </div>
        <div className="sheet" data-testid="record-part4">
          <h1>Part 4 · Options and resources</h1>
          <table><thead><tr><th style={{ width: "30%" }}>Option</th><th style={{ width: "18%" }}>View</th><th>Why</th></tr></thead>
            <tbody>{d.part4.options.map((o) => <tr key={o.name}><td>{o.name}</td><td>{o.view}</td><td>{o.note || "—"}</td></tr>)}</tbody></table>
          <p className="small">Communication methods: {[d.part4.methods.biff && "BIFF Response®", d.part4.methods.clear && "CLEAR", d.part4.methods.builder && "SA Communication Builder (optional)"].filter(Boolean).join(", ") || "none selected"}. {d.part4.methods.note}</p>
          <p className="small">Resources: {[...d.part4.resources, ...d.part4.platform.map((p) => `${p} (free)`)].join(" · ") || "none listed"}.</p>
        </div>
        <div className="sheet" data-testid="record-part5">
          <h1>Part 5 · Open issues and resolution path</h1>
          <table><thead><tr><th style={{ width: "44%" }}>Open issue</th><th style={{ width: "22%" }}>Current step</th><th>Next action and date</th></tr></thead>
            <tbody>{d.part5.issues.length ? d.part5.issues.map((i, n) => <tr key={n}><td>{i.issue}</td><td>{i.step}</td><td>{i.next}</td></tr>) : <tr><td colSpan={3}>No open issues.</td></tr>}</tbody></table>
          <h2>Resolution path</h2>
          <ol>{d.part5.steps.map((s) => <li key={s[0]}><b>{s[0]}</b> — {s[1]}</li>)}</ol>
        </div>
      </div>
    </div>
  );
}
