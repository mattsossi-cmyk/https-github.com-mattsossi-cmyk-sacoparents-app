import React from "react";
import { Link } from "react-router-dom";
import { ArrowLeft } from "lucide-react";

export const POLICY_DATE = "November 28, 2026";
export const CONTACT_LINE = "SA CoParents · 16607 Blanco #703, San Antonio, Texas 78232 · mattsossi@bsossi.com · 210-224-1667";

const linkCls = "text-[#2A0F5F] font-semibold underline underline-offset-2";

export function PolicyLink({ to, children, testid }) {
  return <Link to={to} data-testid={testid} className={linkCls}>{children}</Link>;
}

export function H2({ children }) {
  return <h2 className="font-serif text-2xl text-[#1A1330] mt-10 mb-3">{children}</h2>;
}

export function Prose({ children }) {
  return (
    <div className="prose-soft space-y-3 text-[#1A1330] leading-relaxed [&_p]:text-[#4B4567] [&_ul]:list-disc [&_ul]:pl-5 [&_ul]:space-y-1.5 [&_li]:text-[#4B4567] [&_strong]:text-[#1A1330] text-[15px]">
      {children}
    </div>
  );
}

// Shared page frame for /terms and /legal-requests.
export function LegalPage({ tp, eyebrow, title, version, children }) {
  return (
    <div className="min-h-screen gentle-bg" data-testid={`${tp}-page`}>
      <div className="max-w-3xl mx-auto px-5 sm:px-6 py-10 sm:py-14">
        <Link to="/" className="inline-flex items-center gap-2 text-sm text-[#2A0F5F] hover:text-[#3D1A78] mb-6" data-testid={`${tp}-back-link`}>
          <ArrowLeft size={14} /> Back to SA CoParents
        </Link>
        <div className="eyebrow mb-3">{eyebrow}</div>
        <h1 data-testid={`${tp}-title`} className="font-serif text-3xl sm:text-4xl text-[#1A1330] mb-2 leading-tight">{title}</h1>
        <p data-testid={`${tp}-version`} className="text-sm text-[#6E6787] mb-8">{version}</p>
        <Prose>{children}</Prose>
      </div>
    </div>
  );
}
