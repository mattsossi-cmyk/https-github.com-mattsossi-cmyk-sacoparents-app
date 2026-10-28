import React from "react";

import { alignPrivacyUrl } from "../../lib/alignLinks";

const ALIGN_PRIVACY_URL = alignPrivacyUrl(process.env.REACT_APP_ALIGN_PRIVACY_URL);

const H2 = "font-serif text-2xl sm:text-3xl text-[#1A1330] mb-3";

// The exact Privacy Notice text. Changing anything here requires bumping
// PRIVACY_NOTICE_VERSION and PRIVACY_NOTICE_TEXT_SHA256 in backend/privacy_consent.py.
export function PrivacyNoticeContent() {
  return (
    <div data-testid="privacy-notice-content" className="space-y-10">
      <p data-testid="privacy-notice-updated" className="text-sm text-[#4B4567]">Last updated: October 28, 2026</p>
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
          when needed, SA CoParents administrators. They never go to your co-parent, the court, or any report. You can change your answer at any time on your Account page. Your reflection answers are never sent to
          SACOparentsAlign, and your Foundation Statement is sent only if you choose to share it (see below).
        </p>
        <p id="foundation-align" data-testid="privacy-notice-foundation-align" className="scroll-mt-6">
          <strong>Sharing your step-by-step Foundation Statement with SACOparentsAlign.</strong> Your step-by-step Foundation Statement stays in
          this app unless you choose to share it. A &ldquo;Share with Align&rdquo; button appears after you mark it finished, and nothing is sent
          until you tap it. Each send is your statement as it is at that moment and replaces the copy you sent before. To share, you enter the
          invitation code SACOparentsAlign gave you, once. We keep it encrypted in your account, never show it back, and use it only when you share;
          you can remove it at any time. We send that code, the date you finished, a title such as &ldquo;Mother&apos;s Foundation
          Statement&rdquo;, the statement text (up to 5,000 characters) and your answers by topic: your child&apos;s initials and ages, your shared
          purpose, hopes and goals, your child&apos;s needs, principles and values, and your commitments. Parent names, email addresses, your role and
          your case code are not sent, and your co-parent&apos;s statement is never sent with yours. Your Mother&apos;s or Father&apos;s Foundation
          Statement (below) is never sent to SACOparentsAlign.
        </p>
        <p id="foundation-statement-agreement" data-testid="privacy-notice-foundation-agreement" className="scroll-mt-6">
          <strong>Your Mother&apos;s or Father&apos;s Foundation Statement and the Co-Parenting Agreement.</strong> Your statement saves to your
          account as you type. Only you can see it: your co-parent never can. After you sign it, you can choose to share only your proposals for
          both homes to start or add to a draft Co-Parenting Agreement: your children&apos;s initials and ages, your proposals for the parenting
          schedule, holidays, major decisions, other child costs and moving, your commitments about communication and
          exchanges, school and counselor positions and the outside support guidelines, the activities covenant, cost split and activity limit,
          each child&apos;s 1-year goal, the bullying response steps (not what happened), event attendance, phone, screen and social media rules
          including each child&apos;s devices, and how to handle disagreements and the review period. The name you typed at the top of your
          statement is shown on the agreement. Your purpose and vision, priorities, each child&apos;s needs and current standing, ratings,
          observations, bullying concerns and your support plan stay private. You can also choose to send those same proposals (never the
          private parts) to SA CoParents Align with your own Align invitation code. Both parents can see the agreement, comment on any section
          and work through it item by item; each change records which parent made it and when, makes a new numbered version, and your
          co-parent gets an update inside the app (never an email). It is approved only when you both approve the same version: each approval
          keeps your typed name, the version number, a SHA-256 fingerprint of that version&apos;s text and the time. Then it is locked and a
          final PDF can be downloaded; later changes need a new version you both approve, and earlier versions are kept. Before any version is
          approved by both of you, either parent can stop sharing, which deletes the draft and both parents&apos; shared proposals. The agreement
          opens only when both parents have finished the safety check and the Self Journey. If the safety check shows a concern, the
          agreement is held for the self-guided path with the same screen for both parents that never says who or why; the hold is saved for
          the case without saying which parent, and only an SA CoParents admin can clear it, which is logged.
          &ldquo;Download my information&rdquo; includes your statement and the agreement. Deleting your account deletes your statement and your
          shared proposals; the agreement stays for your co-parent.
        </p>
        <p data-testid="privacy-notice-foundation-align-keep">
          <strong>What SACOparentsAlign does with it.</strong> SACOparentsAlign holds it privately for you only. The professionals assigned to your case,
          your co-parent, the court and SACOparentsAlign&apos;s AI tools see nothing until you choose to include it in your case there, and SACOparentsAlign emails you
          a short notice, without your statement, when it arrives. SACOparentsAlign keeps a statement you include until you remove it, delete your
          SACOparentsAlign account, or ask its Privacy Officer in writing (it acts within 30 days). Until you include it, it stays on hold for you
          only: sending again replaces it, and you can ask the Privacy Officer to remove it. SACOparentsAlign does not delete case information
          automatically after a set time, and copies in its hosting provider&apos;s backups are overwritten after a limited period. Copies already in
          a court submission, or downloaded or printed by others, cannot be recalled. If you have safety concerns, you don&apos;t have to share, and
          you can use Quick Exit at any time.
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
          If you are not signed in, the Communication Builder works only on your phone. It does not use AI, and nothing you type there is saved or sent
          anywhere. When you are signed in, the full Communication Builder can suggest calmer wording with AI (see section 4) and keeps the messages you
          save in your account so you can come back to them; only you can see them. Either way, you copy the finished message and send it yourself.
        </p>
      </section>

      <section id="ai" data-testid="privacy-notice-ai" className="scroll-mt-6 space-y-4">
        <h2 className={H2}>4. AI tools</h2>
        <p>
          Some tools use AI, for example the AI Coach, the Journey Guide, the BIFF Coach, the signed-in Communication Builder and the Foundation
          Statement wording helper. When you use one, the text you type is sent to our AI service providers, OpenAI and Anthropic (Claude), to write a
          reply or a draft. The wording helper also receives the answers on your own statement card with each question, only for that reply.
        </p>
        <p data-testid="privacy-notice-ai-chats-saved">
          Chats with the Journey Guide and the wording helper are saved to your account so you can come back to them. Only you can see them.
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

      <section id="keep" data-testid="privacy-notice-keep" className="scroll-mt-6 space-y-4">
        <h2 className={H2}>5. Keeping, copying and deleting your information</h2>
        <p data-testid="privacy-notice-retention">
          <strong>How long we keep it.</strong> We keep the information saved in your account until you delete your account. We do not delete it
          automatically after a set time. The assessments on the home page, the Safety First check-in and your Mom or Dad statement card are never
          saved, so there is nothing to keep. Access you give a professional ends on the date you set. Copies in our hosting provider&apos;s backups are
          overwritten after a limited period.
        </p>
        <p data-testid="privacy-notice-copy">
          <strong>Getting a copy.</strong> On your Account page, tap &ldquo;Download my information&rdquo; to get a copy of everything your account
          holds straight away, as a page you can open, print or save as a PDF. You can also download your reports as PDFs, or email our Privacy
          Officer from the email address on your account and we will send a copy within 7 business days.
        </p>
        <p data-testid="privacy-notice-delete">
          <strong>Deleting your account.</strong> From the menu, choose &ldquo;Delete my account&rdquo; and type DELETE to confirm. It takes
          effect straight away and removes your profile, saved assessments and results, Foundation Statement, agreements, journal, goals, AI chats,
          documents you sent, share links, invitations, your SACOparentsAlign link and your SACOparentsAlign invitation code. In a case or comparison
          you share with your co-parent or a professional, your part is removed and it shows &ldquo;A parent deleted their account&rdquo;; their own
          information stays with them. For legal record-keeping we keep access logs and consent records, with your name, email and account replaced by
          an anonymous code. Copies someone already downloaded, and anything SACOparentsAlign already holds, can&apos;t be recalled from this app. If
          you can&apos;t sign in, email our Privacy Officer to ask for deletion.
        </p>
        <p data-testid="privacy-notice-unlink">
          <strong>Unlinking from SACOparentsAlign.</strong> On your Account page, choose &ldquo;Unlink Align&rdquo;. SACOparentsAlign straight away
          stops being able to read your Situation Snapshot, Special Needs summaries and, if you chose to share them, your Communication Style answers.
          Anything SACOparentsAlign already saved stays there until you remove it on SACOparentsAlign, delete your SACOparentsAlign account, or ask its
          Privacy Officer in writing. Your SACOparentsAlign invitation code for sharing your Foundation Statement stays in your account until you remove
          it in the Share area or delete your account.
        </p>
      </section>

      <section id="contact" data-testid="privacy-notice-contact" className="scroll-mt-6 space-y-4">
        <h2 className={H2}>6. Questions or complaints</h2>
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
