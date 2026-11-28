import React from "react";

import { CONTACT_LINE, H2, LegalPage, POLICY_DATE, PolicyLink } from "./legal/LegalLayout";

export default function Terms() {
  return (
    <LegalPage tp="terms" eyebrow="Terms of Service" title="Terms of Service" version={`Version 2.0 · Last updated ${POLICY_DATE}`}>
      <p>By creating an account or using SA CoParents (the &ldquo;app&rdquo;), you agree to these Terms. If you do not agree, do not use the app.</p>

      <H2>1. What this app is, and what it isn&rsquo;t</H2>
      <p>
        SA CoParents is an educational tool for separated and divorced parents. It helps you reflect on your child&rsquo;s needs, prepare for
        child-centered mediation, and communicate more calmly. It includes assessments, guided reflections, an AI Coach, a Communication Builder,
        a Foundation Statement and progress tracking.
      </p>
      <p>The app is not:</p>
      <ul>
        <li>legal advice or a substitute for an attorney;</li>
        <li>therapy, mental-health treatment or a clinical evaluation;</li>
        <li>professional mediation or a custody evaluation;</li>
        <li>
          crisis help. If you are in immediate danger, call 911. For domestic violence, call the National Domestic Violence Hotline at
          1-800-799-7233 or text START to 88788. For a mental-health crisis, call or text 988.
        </li>
      </ul>
      <p>Any agreement draft the app produces is a starting point only. It has no legal force until it is reviewed, edited and signed with proper legal guidance.</p>

      <H2>2. Your account</H2>
      <p>
        You must be 18 or older to create an account. The app is for parents and is not directed at children. Keep your password secure and do
        not share your account. You are responsible for activity under your account. If you think someone else has accessed it, email us right away.
      </p>

      <H2>3. Acceptable use</H2>
      <p>You must not:</p>
      <ul>
        <li>use the app to harass, threaten or harm anyone, including your co-parent or child;</li>
        <li>misrepresent who you are to mislead a professional, mediator or court;</li>
        <li>reverse-engineer, scrape, overload or break into the app;</li>
        <li>share content that is unlawful, defamatory or violates others&rsquo; rights;</li>
        <li>use bots, automation or AI agents to use the app for you without our permission.</li>
      </ul>
      <p>We may suspend or close accounts that break these rules.</p>

      <H2>4. Your content stays yours</H2>
      <p>
        You own everything you enter. We claim no ownership. You give us a limited, non-exclusive license to store, process and transmit your
        content only to run the features you use. That includes saving your work, generating AI guidance and summaries, delivering documents you
        choose to send, and sharing with SA CoParents Align if you link accounts. We do not sell your content, use it for advertising, or let it be
        used to train AI models.
      </p>

      <H2>5. Your privacy</H2>
      <p>
        The <PolicyLink to="/privacy-notice" testid="terms-link-privacy">Privacy Notice</PolicyLink> explains what we collect, how long we keep it,
        who can see it and your rights. The page <PolicyLink to="/what-professionals-see" testid="terms-link-pros-see">What professionals can see</PolicyLink>{" "}
        explains exactly what reaches a professional. The <PolicyLink to="/legal-requests" testid="terms-link-legal-requests">Legal Request and Subpoena Policy</PolicyLink>{" "}
        explains how we respond to courts and attorneys. All three are part of these Terms.
      </p>

      <H2>6. AI features</H2>
      <p data-testid="terms-ai-features">
        These features send the text you enter to an AI provider to generate a response: the AI Coach, the Journey Guide, the BIFF Coach, suggested
        wording in the Communication Builder, help with your Foundation Statement, tips and wording help inside the Self-Assessment, the Guide in
        the Educational, Medical and Mental Health forms, the summary that compares both parents&rsquo; communication styles, and the Mediation
        Summary, Co-Parenting Agreement Draft and Improvement plan. Voice typing sends your recording to be turned into text, and the read-aloud
        voice sends the words on the screen to be read aloud; neither is saved. Our AI providers are OpenAI and Anthropic. They may not use your
        content to train their models.
      </p>
      <p>
        AI can be wrong. Its output is a starting point for reflection, not advice or a binding agreement. Read and edit it, and talk to a mediator
        or attorney before relying on it. Remove names and sensitive details when you ask for suggested wording.
      </p>

      <H2>7. Sharing</H2>
      <p>
        Nothing leaves your account unless you choose the recipient and the content, or accept a professional&rsquo;s case invitation. You decide
        who you share with. We do not vet, endorse or have a relationship with professionals or other people you choose.
      </p>
      <ul data-testid="terms-sharing-list">
        <li><strong>Documents sent by email.</strong> The recipient gets a notice and a one-time code, not the document. The link lasts 7 days, and you can cancel it before it is opened.</li>
        <li><strong>Professional invitations.</strong> You choose the professional, the reports and view-only or view-and-download access. Access lasts 7, 30, 60 or 90 days, and you can turn it off at any time.</li>
        <li><strong>Share links you copy.</strong> Anyone holding the link, and its passphrase if you set one, can open it until it expires after 7 or 30 days. Treat it like a key.</li>
        <li><strong>Case invitations.</strong> After you accept, the professional sees whether each requested step is not started, in progress or done, with dates, but not your answers.</li>
        <li><strong>Joint reports.</strong> These are made only after both parents agree to compare.</li>
        <li><strong>SA CoParents Align.</strong> Align receives only what the What professionals can see page lists, and only after you link accounts. You can unlink at any time on your Account page.</li>
      </ul>
      <p>Once someone downloads a copy, we cannot recall it.</p>

      <H2>8. Service availability</H2>
      <p>We work to keep the app available but cannot guarantee uninterrupted access. We may pause, update or retire features. We will try to announce significant changes in advance.</p>

      <H2>9. Disclaimer of warranties</H2>
      <p>
        The app is provided &ldquo;as is&rdquo; and &ldquo;as available.&rdquo; To the fullest extent the law allows, we disclaim all express,
        implied and statutory warranties. This includes merchantability, fitness for a particular purpose, accuracy and non-infringement. We do not
        warrant that AI output is accurate, complete, suitable for your situation or legally enforceable.
      </p>

      <H2>10. Limitation of liability</H2>
      <p>
        To the fullest extent the law allows, we are not liable for indirect, incidental, special, consequential or punitive damages. This includes
        lost profits, lost data or emotional distress, even if we were told they were possible. Our total liability for any claim is limited to the
        greater of what you paid us in the 12 months before the claim, or $100.
      </p>

      <H2>11. Indemnification</H2>
      <p>You agree to defend and indemnify us against claims arising from your misuse of the app, the content you submit, or your violation of these Terms or anyone&rsquo;s rights.</p>

      <H2>12. Ending your account</H2>
      <p>
        You can delete your account and everything in it at any time on the{" "}
        <PolicyLink to="/delete-account" testid="terms-link-delete">Delete your account</PolicyLink> page. Deleting your SA CoParents account does
        not delete a linked SA CoParents Align account; delete that on Align. We may suspend or close your account if you break these Terms or harm
        others. Sections 9, 10 and 11 continue after your account ends.
      </p>

      <H2>13. Changes to these Terms</H2>
      <p>We may update these Terms. For a material change, such as a new restriction on use, we will email you before it takes effect. The version number and date at the top show the current version.</p>

      <H2>14. Governing law</H2>
      <p>Texas law governs these Terms, without regard to conflict-of-laws rules. Disputes will be resolved only in the state or federal courts in Bexar County, Texas.</p>

      <H2>15. Contact</H2>
      <p data-testid="terms-contact">{CONTACT_LINE}</p>
    </LegalPage>
  );
}
