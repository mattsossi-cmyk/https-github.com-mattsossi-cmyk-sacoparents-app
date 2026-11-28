import React from "react";

// Align's own "who can see your information" notice; set REACT_APP_ALIGN_NOTICE_URL when Align gives its address.
export const ALIGN_NOTICE_URL = process.env.REACT_APP_ALIGN_NOTICE_URL;

export function AlignNoticeLink({ testid, className = "" }) {
  return (
    <a
      href={ALIGN_NOTICE_URL}
      target="_blank"
      rel="noopener noreferrer"
      data-testid={testid}
      className={`inline-block font-semibold text-[#3D1A78] underline underline-offset-2 ${className}`}
    >
      Read who can see your information on SA CoParents Align
      <span className="sr-only"> (opens in a new tab)</span>
    </a>
  );
}

// Who can see your information: the in-app Safety First check-in is never saved; SA CoParents Align is the case-code option.
export function ProfessionalAccessNotice({ testid = "professional-access-notice", className = "", showTitle = true }) {
  return (
    <section
      data-testid={testid}
      aria-labelledby={showTitle ? `${testid}-title` : undefined}
      className={`rounded-xl border border-purple-200 bg-[#F5F1FB] px-3.5 py-3 text-[0.8125rem] leading-relaxed text-[#2A0F5F] space-y-2 ${className}`}
    >
      {showTitle && (
        <h3 id={`${testid}-title`} className="font-bold text-sm">
          <i className="fa-solid fa-user-shield mr-1.5" aria-hidden="true"></i>Who can see your information
        </h3>
      )}
      <p>
        The Safety First check-in in this app stays on your own screen. Your answers are never saved, shown to anyone else, or sent anywhere.
      </p>
      <p>
        If you have a case code, you can also answer on SA CoParents Align. There, your co-parent never sees your answers. The professionals assigned
        to your case and a small number of SA CoParents administrators can, and every view is recorded.
      </p>
      <p>
        Nothing about your answers appears in this app&apos;s reports or documents. They show only &ldquo;Safety step: completed on
        SA CoParents Align&rdquo; or, when this app can&apos;t know, &ldquo;Safety step: see SA CoParents Align&rdquo;.
      </p>
      <AlignNoticeLink testid={`${testid}-align-link`} />
    </section>
  );
}
