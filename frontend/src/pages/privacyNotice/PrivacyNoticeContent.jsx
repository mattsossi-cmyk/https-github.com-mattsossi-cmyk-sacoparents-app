import React from "react";

const ALIGN_PRIVACY_URL = process.env.REACT_APP_ALIGN_PRIVACY_URL;

const H2 = "font-serif text-2xl sm:text-3xl text-[#1A1330] mb-3";

// The exact Privacy Notice text. Changing anything here requires bumping
// PRIVACY_NOTICE_VERSION and PRIVACY_NOTICE_TEXT_SHA256 in backend/privacy_consent.py.
export function PrivacyNoticeContent() {
  return (
    <div data-testid="privacy-notice-content" className="space-y-10">
      <section id="promise" data-testid="privacy-notice-promise" className="scroll-mt-6">
        <h2 className={H2}>1. Our promise</h2>
        <p>
          We treat information about your family as confidential. We never sell your information or your child&apos;s information. We use it only to run
          the app and the services you ask for. We share it only as described in this notice or with your permission.
        </p>
      </section>

      <section id="collect" data-testid="privacy-notice-collect" className="scroll-mt-6 space-y-4">
        <h2 className={H2}>2. Information we collect</h2>
        <p>
          <strong>About you (parent or guardian):</strong> name, email, phone, username, password (stored encrypted), home city or ZIP, your relationship
          to each child, and messages you send.
        </p>
        <div>
          <p>
            <strong>About your child, as you choose to enter it:</strong>
          </p>
          <ul className="list-disc pl-6 mt-2 space-y-2">
            <li>
              <strong>Educational:</strong> school, grade, report cards, IEP or 504 plans, ARD meeting notes, teacher communications, attendance and
              discipline records.
            </li>
            <li>
              <strong>Medical:</strong> diagnoses, medications, allergies, doctor and therapy notes, immunization records.
            </li>
            <li>
              <strong>Psychological and behavioral:</strong> evaluations, counseling or therapy information, behavior plans, developmental assessments.
            </li>
          </ul>
        </div>
        <p>
          <strong>Technical data:</strong> device type, browser, IP address, log-in times and app usage, collected to keep the app secure and working. We
          do not use analytics or advertising trackers.
        </p>
        <p>We call the medical, psychological and special-education information above Sensitive Family Information.</p>
        <p data-testid="privacy-notice-who-can-see">
          <strong>Who can see your information.</strong> The Safety First check-in in this app stays on your own screen. Your answers are never
          saved, shown to anyone else, or sent anywhere. If you have a case code, you can also answer on SACOparentsAlign. There, your co-parent
          never sees your answers. The professionals assigned to your case and a small number of SA CoParents administrators can, and every view is
          recorded. Nothing about your answers appears in this app&apos;s reports or documents. They show only &ldquo;Safety step: completed on
          SACOparentsAlign&rdquo; or, when this app can&apos;t know, &ldquo;Safety step: see SACOparentsAlign&rdquo;.
          SACOparentsAlign has its own privacy terms:{" "}
          <a href={ALIGN_PRIVACY_URL} target="_blank" rel="noopener noreferrer" className="font-semibold text-[#3D1A78] underline" data-testid="privacy-notice-align-terms">
            read SACOparentsAlign&apos;s privacy terms<span className="sr-only"> (opens in a new tab)</span>
          </a>
          .
        </p>
        <p data-testid="privacy-notice-align-sharing">
          <strong>Sharing with SACOparentsAlign.</strong> If you link your account to SACOparentsAlign with a link code, SACOparentsAlign can read your
          Situation Snapshot and Special Needs summaries. Your four Communication Style answers (your three choices and the message you pasted, with the
          date you answered) are sent to SACOparentsAlign only if you say yes. There they are seen only by the professionals assigned to your case and,
          when needed, SA CoParents administrators. They never go to your co-parent, the court, or any report. You can change your answer at any time on your Account page. Your reflection and Foundation Statement answers are never sent to
          SACOparentsAlign.
        </p>
      </section>

      <section id="assessments" data-testid="privacy-notice-assessments" className="scroll-mt-6 space-y-4">
        <h2 className={H2}>3. Assessments and the Communication Builder</h2>
        <p>
          The Self Assessment, Parallel Parenting, Co-Parenting, Medical, Educational and Mental Health assessments on the Self Journey work only on
          your own screen. You tap answers; there are no typing boxes. Your answers are not saved on SA CoParents and never go to your co-parent. They
          disappear when you leave or refresh the page or use Quick Exit.
        </p>
        <p>
          This device remembers only which Self Journey pages you have finished, never your answers. Quick Exit and &ldquo;Clear my progress&rdquo;
          erase it.
        </p>
        <p data-testid="privacy-notice-assessments-align">
          Sharing your results with SACOparentsAlign is optional. You first say who you are and tick a consent box. The app then saves a results file
          (your answers and results) on your device, and you upload it on SACOparentsAlign yourself. It never goes to your co-parent, and SA CoParents
          does not keep a copy.
        </p>
        <p data-testid="privacy-notice-older-tools">
          Some older tools still save what you enter to your account, so you can come back to it and download reports: the earlier Self-Assessment,
          the 67-question Co-Parenting Assessment, the Child&apos;s Specific Needs forms, the Parallel Parenting Option Builder and the guided Self
          Journey.
        </p>
        <p data-testid="privacy-notice-comm-builder">
          The Communication Builder works only on your phone. It does not use AI, and nothing you type there is saved or sent anywhere. You copy the
          finished message and send it yourself.
        </p>
      </section>

      <section id="ai" data-testid="privacy-notice-ai" className="scroll-mt-6 space-y-4">
        <h2 className={H2}>4. AI tools</h2>
        <p>
          Some tools use AI, for example the AI Coach, the Journey Guide and the BIFF Coach. When you use one, the text you type is sent to our AI
          service providers, OpenAI and Anthropic (Claude), to write a reply or a draft.
        </p>
        <p>A warning appears above every AI input.</p>
        <p>
          Please do not enter personal or sensitive information, such as names, birth dates, Social Security or ID numbers, contact details, or medical or
          psychological details. Use general wording and add specifics after the draft is written.
        </p>
        <p>AI drafts can contain mistakes. Review every draft before you send it.</p>
        <p data-testid="privacy-notice-no-ai-training">We do not use your answers to train AI models.</p>
        <p data-testid="privacy-notice-voice-typing">
          If you use voice typing, your recording goes to our AI provider only to turn it into text and is not saved.
        </p>
      </section>

      <section id="contact" data-testid="privacy-notice-contact" className="scroll-mt-6 space-y-4">
        <h2 className={H2}>5. Questions or complaints</h2>
        <p>
          Contact our Privacy Officer, Matt Sossi, at{" "}
          <a href="mailto:mattsossi@bsossi.com" data-testid="privacy-notice-email" className="text-[#3D1A78] font-semibold underline underline-offset-2">
            mattsossi@bsossi.com
          </a>
          . You may also file a complaint with the Texas Attorney General&apos;s Consumer Protection Division. We will never retaliate against you for
          making a complaint.
        </p>
      </section>
    </div>
  );
}
