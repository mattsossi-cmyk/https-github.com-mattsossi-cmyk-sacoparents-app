import React, { useEffect, useState } from "react";
import { Navigate } from "react-router-dom";
import { Activity, ShieldCheck } from "lucide-react";

import AppShell from "../components/AppShell";
import { useAuth } from "../context/AuthContext";
import { api } from "../lib/api";

const when = (iso) => (iso ? new Date(iso).toLocaleString([], { dateStyle: "medium", timeStyle: "short" }) : "–");
const replyText = (r) => [r?.ok !== undefined && `ok: ${r.ok}`, r?.case_status && `case status: ${r.case_status}`, r?.detail].filter(Boolean).join(" · ") || "–";

function LiveCheck({ s }) {
  const status = s?.last_status ?? "not checked yet";
  return (
    <div className="rounded-2xl border border-[#E5E0EE] bg-white p-5 mt-6" data-testid="align-live-check">
      <div className="text-[0.6875rem] uppercase tracking-[0.18em] font-bold text-[#6E6787]">sacoparentsalign.com · checked every hour</div>
      <p className="font-serif text-2xl text-[#1A1330] mt-1" data-testid="align-live-status">{s?.up ? "Answering" : "Not answering yet"}</p>
      <p className="text-sm text-[#4B4567] mt-1" data-testid="align-live-detail">
        Last check {when(s?.last_checked_at)} · reply {String(status)}
        {s?.notified_at ? ` · emailed you ${when(s.notified_at)}` : ""}
      </p>
    </div>
  );
}

function SendRows({ sends }) {
  if (!sends.length) return <p className="text-sm text-[#6E6787] mt-3" data-testid="align-log-empty">No test sends yet.</p>;
  return (
    <ul className="divide-y divide-[#E5E0EE] mt-3" data-testid="align-log-list">
      {sends.map((x, i) => (
        <li key={`${x.at}-${i}`} className="py-3 text-sm" data-testid={`align-log-row-${i}`}>
          <div className="font-semibold text-[#1A1330]">{when(x.at)} · {x.sender}</div>
          <div className="text-[#4B4567]">Align replied {String(x.http_status)} · {replyText(x.reply)}</div>
        </li>
      ))}
    </ul>
  );
}

// Owner only: when each test parent sent, and what Align replied. Never the statement text or codes.
export default function AdminAlignTestLog() {
  const { user, loading } = useAuth();
  const [data, setData] = useState(null);
  const [err, setErr] = useState("");
  useEffect(() => {
    if (!user) return;
    api.get("/analytics/admin/align-test-log").then((r) => setData(r.data))
      .catch((e) => setErr(e?.response?.status === 403 ? "forbidden" : "error"));
  }, [user]);

  if (loading) return null;
  if (!user) return <Navigate to="/login" replace />;
  if (err === "forbidden") {
    return (
      <AppShell>
        <div className="card-soft p-8 text-center max-w-lg mx-auto" data-testid="align-log-forbidden">
          <ShieldCheck size={20} className="mx-auto text-[#965231] mb-3" />
          <h2 className="font-serif text-2xl text-[#1A1330]">Admin only</h2>
          <p className="text-sm text-[#4B4567] mt-2">This page is restricted to the SA CoParents app owner.</p>
        </div>
      </AppShell>
    );
  }
  return (
    <AppShell>
      <div className="max-w-3xl mx-auto px-1 py-6" data-testid="align-log-page">
        <div className="text-[0.6875rem] uppercase tracking-[0.22em] font-bold text-[#3D1A78] inline-flex items-center gap-2">
          <Activity size={12} /> Private · owner only
        </div>
        <h1 className="font-serif text-4xl sm:text-5xl text-[#1A1330] mt-2">Align test sends</h1>
        <p className="text-sm text-[#4B4567] mt-2">Each Foundation Statement test send: when, which test parent, and Align&rsquo;s reply. Statement text and codes are never kept here.</p>
        {err === "error" && <p className="text-sm text-[#B02A2A] mt-4" data-testid="align-log-error">Couldn&rsquo;t load the log. Please refresh.</p>}
        {data && <LiveCheck s={data.live_check} />}
        {data && (
          <section className="rounded-2xl border border-[#E5E0EE] bg-white p-5 mt-4">
            <h2 className="font-serif text-xl text-[#1A1330]">Test sends</h2>
            <SendRows sends={data.sends} />
          </section>
        )}
      </div>
    </AppShell>
  );
}
