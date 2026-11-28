import React from "react";

import { CONTACT_LINE, H2, LegalPage, POLICY_DATE } from "./legal/LegalLayout";
import { BACKUP_PERIODS } from "../lib/proVisibility";

export default function LegalRequests() {
  return (
    <LegalPage tp="legal-requests" eyebrow="Legal Request and Subpoena Policy" title="SA CoParents Legal Request and Subpoena Policy" version={`Version 1.0 · Effective ${POLICY_DATE}`}>
      <p>
        SA CoParents is a private place for parents to reflect and prepare. It is not built to create court evidence. This policy explains how we
        respond when an attorney, court or agency asks for a parent&rsquo;s information.
      </p>

      <H2>1. Parents can get their own records</H2>
      <p>
        You do not need a subpoena to get a parent&rsquo;s records. Each parent can download their own reports and documents from their account at
        any time. If you represent a parent who uses SA CoParents, ask your client for the records. We cannot give one parent&rsquo;s records to the
        other parent or the other parent&rsquo;s attorney without valid legal process.
      </p>

      <H2>2. What we require</H2>
      <p>We produce records only in response to one of these:</p>
      <ul>
        <li>a valid subpoena issued under the Texas Rules of Civil Procedure, or a valid out-of-state subpoena properly domesticated in Texas;</li>
        <li>a court order signed by a judge;</li>
        <li>a search warrant or other legal process that applies to us, for law enforcement.</li>
      </ul>
      <p>
        We do not respond to informal requests: letters, emails or calls from attorneys, parties, mediators or professionals. Serve legal process on
        SA CoParents at 16607 Blanco #703, San Antonio, Texas 78232. You may also send a courtesy copy to mattsossi@bsossi.com.
      </p>
      <p>The request must name the account holder (name and the email address on the account) and describe the specific records sought and the date range.</p>

      <H2>3. We tell the parent first</H2>
      <p>
        Before we produce anything, we email the parent whose information is requested. We include a copy of the request. We then wait 10 business
        days before producing, so the parent can object or seek a protective order through their own attorney.
      </p>
      <p>
        We do not give this notice only when a court order forbids it, or when we believe in good faith that notice would put someone at risk of
        serious harm. If notice was delayed, we give it once the reason ends.
      </p>

      <H2>4. We produce only what is described</H2>
      <p>
        We produce only the records the request specifically describes, for the stated date range. We never produce a whole account. We do not
        produce the other parent&rsquo;s information unless the request names that parent too and meets section 2 for them. If a request is too
        broad or unclear, we ask the requester to narrow it.
      </p>

      <H2>5. What we may not have</H2>
      <p data-testid="legal-requests-may-not-have">
        We can only produce what we still hold. Content a parent deleted is gone once our hosting provider&rsquo;s backup copies are overwritten:
        {" "}{BACKUP_PERIODS}. Safety answers given on SA CoParents Align are kept on Align, not in SA CoParents; requests for them go to Align. If
        the safety check in a parent&rsquo;s Self Journey needed a review, those answers are kept in SA CoParents and seen only by named safety
        reviewers; we produce them only as described in this policy. SA CoParents does not keep children&rsquo;s medical, educational or
        psychological records or documents, only answers parents type.
      </p>

      <H2>6. Emergencies</H2>
      <p>
        If we believe in good faith that someone faces imminent danger of death or serious physical injury, we may share the minimum information
        needed with law enforcement without waiting for legal process. We record what we shared and why. Anyone in immediate danger should call 911.
      </p>

      <H2>7. How we produce records</H2>
      <p>We produce records as PDF files. On request, we include a business records affidavit. We currently charge no fee.</p>

      <H2>8. Our records of requests</H2>
      <p>We keep a log of every legal request: who asked, what was asked for, what we produced, when, and when we told the parent.</p>

      <H2>9. Changes</H2>
      <p>We may update this policy. The version and date at the top show the current version.</p>

      <p data-testid="legal-requests-contact" className="pt-6"><strong>Contact for legal process:</strong> {CONTACT_LINE}</p>
    </LegalPage>
  );
}
