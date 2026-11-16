"""
Server-side renderer for the Bexar County "Order of Referral to SA CoParents Align".

The text below is taken word for word from SA_CoParents_Align_Referral_Order_v2 (owner-supplied, revised v2).
The signed order is rendered HERE (not from the browser) so the stored copy is the
document of record. Any change to the legal text must bump TEMPLATE_VERSION.
"""

from html import escape

TEMPLATE_VERSION = "bexar-align-referral-v3"


def _v(value, width="160px", center=True):
    """A filled-in blank, rendered as bold underlined text."""
    text = escape(str(value)) if value not in (None, "") else "&nbsp;"
    align = "center" if center else "left"
    return (f'<span class="blank" style="min-width:{width};text-align:{align}">{text}</span>')


def _box(checked):
    return '<span class="box">&#10003;</span>' if checked else '<span class="box"></span>'


def _date(iso):
    """yyyy-mm-dd -> 'November 15, 2026'."""
    if not iso:
        return ""
    try:
        from datetime import date
        y, m, d = (int(x) for x in iso.split("-"))
        dt = date(y, m, d)
        return f"{dt.strftime('%B')} {dt.day}, {dt.year}"
    except Exception:
        return iso


def _mdy(iso):
    """yyyy-mm-dd -> MM/DD/YYYY (the v2 form's date style for the protective-order expiry)."""
    if not iso:
        return ""
    try:
        y, m, d = iso.split("-")
        return f"{int(m):02d}/{int(d):02d}/{y}"
    except Exception:
        return iso


CSS = """
@page { size: letter portrait; margin: 0.65in 0.75in; }
body { margin:0; background:#fff; }
.paper { font-family:"Times New Roman",Times,Georgia,serif; font-size:11.5pt; line-height:1.38; color:#000;
         max-width:8.5in; margin:0 auto; padding:0.7in 0.75in; box-sizing:border-box; }
@media print { .paper { padding:0; } }
.c { text-align:center; } .b { font-weight:bold; } .r { text-align:right; }
.blank { display:inline-block; border-bottom:1.25px solid #000; font-weight:bold; padding:0 4px 1px; }
.caption { display:grid; grid-template-columns:1fr 22px 1fr; margin:8px 0 14px; }
.div { display:flex; flex-direction:column; justify-content:space-between; align-items:center; font-weight:bold; line-height:1.15; }
h2 { text-align:center; font-size:13pt; text-transform:uppercase; letter-spacing:.02em; margin:14px 0 10px;
     border-top:1.5px solid #000; border-bottom:1.5px solid #000; padding:6px 0; }
.h { font-weight:bold; margin:13px 0 5px; break-after:avoid; }
.sh { font-weight:bold; margin:8px 0 4px; break-after:avoid; }
p { margin:0 0 8px; text-align:justify; }
ol, ul { margin:4px 0 8px; padding-left:24px; } li { margin-bottom:4px; text-align:justify; }
.opt { display:flex; gap:8px; align-items:flex-start; margin:5px 0 5px 8px; text-align:justify; }
.box { display:inline-flex; align-items:center; justify-content:center; width:14px; height:14px; min-width:14px;
       border:1.3px solid #000; margin-top:3px; font:bold 11px Arial,sans-serif; }
.keep { break-inside:avoid; }
.sig { margin-top:22px; display:flex; justify-content:flex-end; }
.sigbox { width:310px; text-align:center; }
.esig { border-bottom:1.25px solid #000; min-height:22px; font-style:italic; }
.grid2 { display:grid; grid-template-columns:1fr 1fr; gap:36px; }
.meta { margin-top:28px; border-top:1px solid #999; padding-top:8px; font:9pt Arial,sans-serif; color:#333; }
"""


def render_order_html(o: dict, signature: dict | None = None, document_id: str = "") -> str:
    """o = the order's `fields` dict. signature = {name, signed_at_display} once signed."""
    plural = o.get("minor_child_label") == "children"
    cost_equal = o.get("cost_option") == "equal"
    cost_alt = o.get("cost_option") == "alternative"
    district = o.get("judicial_district", "")

    if signature:
        signed_line = (f'<div class="esig">/s/ {escape(signature["name"])}</div>'
                       f'<div style="font-size:9pt">Electronically signed {escape(signature["signed_at_display"])}</div>')
    else:
        signed_line = '<div class="esig"></div>'

    meta = ""
    if signature:
        meta = (f'<div class="meta">SA CoParents Align digital order · Document ID {escape(document_id)} · '
                f'Template {TEMPLATE_VERSION} · SHA-256 of this document is recorded in the Align audit log.</div>')

    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<title>Order of Referral to SA CoParents Align — Cause No. {escape(o.get('cause_number',''))}</title>
<style>{CSS}</style></head>
<body><main class="paper">

<div class="c b" style="margin-bottom:8px">CAUSE NO. {_v(o.get('cause_number'), '220px')}</div>

<div class="caption">
  <div class="c">
    <div class="b">IN THE INTEREST OF</div>
    <div style="margin:6px 0">{_v((o.get('child_names') or '').upper(), '92%')}</div>
    <div class="b">{'MINOR CHILDREN' if plural else 'A MINOR CHILD'}</div>
  </div>
  <div class="div"><span>§</span><span>§</span><span>§</span><span>§</span><span>§</span></div>
  <div class="c" style="padding-left:8px">
    <div class="b">IN THE DISTRICT COURT</div>
    <div class="b" style="margin:6px 0">{_v(district, '65px')} JUDICIAL DISTRICT</div>
    <div class="b">BEXAR COUNTY, TEXAS</div>
  </div>
</div>

<h2>Order of Referral to SA CoParents Align</h2>

<p>SA CoParents Align is a child-focused system that helps parents step outside their individual positions and focus on identifying and meeting the needs of their child or children. The system identifies each parent’s perspective, areas of agreement and disagreement, and helps the SA CoParents Align professional develop a foundation for practical parenting options and resources tailored to the children’s needs.</p>

<div class="h">1. Appointment, Registration, and Participation</div>
<p><b>Appointed SA CoParents Align Professional:</b> {_v(o.get('appointed_professional'), '320px', center=False)}</p>
<p><b>Referral Date:</b> {_v(_date(o.get('referral_date')), '155px')} &nbsp;&nbsp;&nbsp;&nbsp;&nbsp; <b>Completion Deadline:</b> {_v(_date(o.get('completion_deadline')), '155px')}</p>
<p>The appointed professional shall send each parent an invitation link within {_v(o.get('invite_days'), '42px')} days of the date of this Order.</p>
<p style="margin-bottom:2px">Each parent is <b>ORDERED</b> to:</p>
<ol>
<li>Download and register with the SA CoParents App (or use <b>sacoparentsalign.com</b> on a computer) within {_v(o.get('register_days'), '42px')} days of receiving the invitation link.</li>
<li>Select the <b>Court-Ordered Path</b>.</li>
<li>Accept the invitation link provided by the appointed SA CoParents Align professional.</li>
<li>Independently complete only the assessments and documents selected by the Court below.</li>
<li>Attend any separately scheduled professional interview; review and sign each completed assessment to confirm it accurately reflects that parent’s statements.</li>
<li>Promptly notify the appointed professional if the parent needs an accommodation, language assistance, or an alternative to the app in order to participate.</li>
</ol>

<div class="keep">
<div class="sh">Required Acknowledgments Before Starting an Assessment</div>
<p style="margin-bottom:2px">Each parent shall read and sign the following three acknowledgments before starting an assessment:</p>
<ul>
<li><b>Confidentiality Acknowledgment</b> — explains how the parent’s information is protected, who may see it (including the appointed professional and the Court), and what the other parent can and cannot see.</li>
<li><b>Professional Relationship Acknowledgment</b> — explains that the appointed professional remains neutral, is not the parent’s therapist, counselor, or attorney, and reports to the Court.</li>
<li><b>AI Use Acknowledgment</b> — explains that SA CoParents Align uses AI-assisted tools to help organize information and that every report to the Court is reviewed and finalized by the appointed professional.</li>
</ul>
<p>The court-ordered assessments become available to a parent after that parent has signed and submitted all three acknowledgments.</p>
</div>

<div class="keep">
<div class="h">2. Court-Selected Assessments and Documents (check all that apply)</div>
<div class="opt">{_box(o.get('assess_coparenting'))}<span><b>Co-Parenting Assessment</b> — each parent identifies the child’s needs, goals, concerns, and perspectives.</span></div>
<div class="opt">{_box(o.get('assess_foundation'))}<span><b>Foundation Statement</b> — each parent describes child-focused priorities, goals, and interests. (See Section 5.)</span></div>
<div class="opt">{_box(o.get('assess_agreement'))}<span><b>Co-Parenting Agreement</b> — where safe and appropriate, explore practical commitments to improve co-parenting; no agreement is required. (See Section 5A.) Selecting the Co-Parenting Agreement also selects the Foundation Statement.</span></div>
<div class="opt">{_box(o.get('assess_legal_report'))}<span><b>Professional Legal Report</b> — the appointed professional shall prepare and submit to the Court the SA CoParents Align Professional Legal Report (Legal Lens Review and Report to Court), which includes: a case and assessment overview; an alignment snapshot with each parent’s perspective; the joint co-parenting assessment; child-focused legal issues; options and resources; conflict-resolution pathways; a legal conflict and agreement-building analysis; the professional’s legal statement and roadmap; a concise court summary; the AI-assisted drafting disclosure; and the professional’s certification and verification required by Section 6C. The report contains no custody recommendation, credibility determination, diagnosis, or legal conclusion. (See Section 7.)</span></div>
<p style="margin-top:6px">Only the items selected above are required. Sections 5 and 5A apply only to the extent the corresponding item is selected.</p>
</div>

<div class="keep">
<div class="h">3. Family Violence / IPV — Referral Information (check all that apply)</div>
<div class="opt">{_box(o.get('fv_alleged'))}<span>One or both of the parties have alleged that family violence or intimate partner violence (IPV) has occurred.</span></div>
<div class="opt">{_box(o.get('fv_no_evidence'))}<span>No evidence of family violence or IPV has been presented to the Court at the time of this referral.</span></div>
<div class="opt">{_box(o.get('fv_not_determined'))}<span>The Court has not determined whether family violence or IPV has occurred.</span></div>
<div class="opt">{_box(o.get('protective_order'))}<span>A protective order is in effect between the parties (Cause No. {_v(o.get('po_cause_number') if o.get('protective_order') else '', '170px', center=False)}; expires {_v(_mdy(o.get('po_expires')) if o.get('protective_order') else '', '120px')}).</span></div>
<p style="margin-top:6px">More than one box may be checked. These selections do not constitute a judicial finding that family violence or IPV has or has not occurred. The appointed professional shall screen each parent separately for safety concerns and implement appropriate safeguards. This referral does not require direct parent-to-parent contact, override protective orders, or require participation in unsafe joint activities.</p>
</div>

<div class="keep">
<div class="h">4. Purpose and Impact of the Referral</div>
<p>Each parent may express goals, concerns, interests, and views about the child’s needs. The referral helps the professional identify areas of alignment, areas of difference, and practical child-focused options and resources. It does not require either parent to agree or surrender a contested position.</p>
</div>

<div class="keep">
<div class="h">5. Foundation Statement — Parent Review and Approval</div>
<p><i>This Section applies only if the Court has selected the Foundation Statement in Section 2.</i></p>
<p>Each parent’s responses in the Foundation Statement module, together with that parent’s responses to any other assessments selected by the Court, shall be used to generate an individual draft Foundation Statement. The draft is intended to reflect that parent’s voice, including the parent’s goals for the child or children, concerns, and understanding of their needs. Each parent shall review the draft, make any necessary corrections or changes, and determine whether it accurately reflects that parent’s perspective. When satisfied, the parent shall approve and submit the Foundation Statement to the appointed SA CoParents Align professional. The approved Foundation Statements will help the professional identify areas of alignment and disagreement and develop a foundation for practical parenting options and appropriate resources directed toward meeting the children’s needs.</p>
</div>

<div class="h">5A. Co-Parenting Agreement — Parent Review and Approval</div>
<p><i>This Section applies only if the Court has selected the Co-Parenting Agreement in Section 2. If it is not selected, the professional shall not prepare a proposed Co-Parenting Agreement under this Order.</i></p>
<p>After both parents have reviewed, approved, and submitted their individual Foundation Statements, the appointed SA CoParents Align professional shall review the statements and, where safe and appropriate, prepare a proposed Co-Parenting Agreement identifying shared goals and practical parenting arrangements intended to meet the children’s needs. If the professional determines, after safety screening, that preparing a proposed agreement would not be safe or appropriate, the professional shall not prepare one and shall state that determination in the report to the Court.</p>
<p>If either parent’s Foundation Statement has not been submitted by the Completion Deadline, no proposed Co-Parenting Agreement shall be prepared, and the professional shall proceed under Section 7.</p>
<p>The proposed Co-Parenting Agreement shall be provided to each parent for review. Each parent may consult with their attorney and request revisions before deciding whether to approve the agreement.</p>
<p>Any signed Co-Parenting Agreement does not waive either party’s legal rights or modify an existing Court order unless approved and adopted by the Court.</p>

<div class="h">6. Privacy, Professional Independence, and Use of Artificial Intelligence</div>
<div class="sh">A. Protection of Information</div>
<p>Information provided through the voluntary SA CoParents App Self Journey shall not be shared with the appointed SA CoParents Align professional merely because this referral has been ordered.</p>
<p>Information collected through the Court-Ordered Path shall be used for purposes authorized by the Court. Access to and disclosure of assessment information and professional reports shall be governed by applicable law, written authorizations, and Court orders. This Order does not create an independent evidentiary privilege.</p>
<div class="sh">B. Role of the Appointed Professional</div>
<p>The appointed SA CoParents Align professional serves in a neutral capacity. The professional does not represent either parent and does not provide legal advice, therapy, or counseling through this assessment process. Participation does not establish an attorney-client or therapeutic relationship; each parent may consult independent counsel.</p>
<div class="sh">C. Use of Artificial Intelligence (AI)</div>
<p>AI-assisted tools may organize information and draft assessment materials, but AI-generated material alone shall not constitute evidence or a professional finding submitted to the Court.</p>
<p><b>SA Communication Builder.</b> Parents may independently use the SA Communication Builder to develop suggested communications or responses to co-parenting questions. AI-generated responses to queries submitted through the SA Communication Builder shall not be reviewed, considered, or incorporated into the appointed SA CoParents Align professional’s assessment or report to the Court. The SA Communication Builder operates separately from the court-ordered assessment process.</p>
<p style="margin-bottom:2px"><b>Professional Verification of Reports.</b> Every report submitted to the Court by the appointed SA CoParents Align professional shall include a verification, signed by the professional, stating that:</p>
<ul>
<li>the professional personally reviewed the assessment information and other materials on which the report is based;</li>
<li>AI-assisted tools, if any were used, served only to organize information, summarize parent responses, or produce draft text;</li>
<li>the professional reviewed any AI-assisted content against the underlying source information, corrected or revised it as necessary, and adopted only what the professional independently confirmed to be accurate; and</li>
<li>every finding, conclusion, and recommendation in the report reflects the professional’s own independent professional judgment and was not adopted from AI-generated material without that judgment.</li>
</ul>
<p>The professional remains responsible for the entire content of the report.</p>

<div class="h">7. SA CoParents Align Report to the Court</div>
<div class="sh">Preparation of the Report</div>
<p>Within {_v(o.get('report_days'), '42px')} days after the Completion Deadline, the appointed professional shall prepare a report to the Court based on the available assessment information and on any Foundation Statements and Co-Parenting Agreement selected by the Court and completed.</p>
<p>If the Court has selected the Professional Legal Report in Section 2, the report required by this Section shall be prepared in the form of the SA CoParents Align Professional Legal Report described in Section 2, shall include the professional’s certification and verification under Section 6C, and shall be submitted within the time stated above. The professional shall not make legal determinations reserved for the Court.</p>
<p>If one or both parents do not complete a selected Foundation Statement, or the parents do not reach a selected Co-Parenting Agreement, the professional shall nevertheless prepare a report, to the extent supported by available information, identifying areas of alignment, areas of disagreement, and practical child-focused options and resources.</p>
<p>The report shall identify incomplete assessments or documents and resulting limitations. The professional shall not make legal determinations reserved for the Court.</p>
<p>Any submission must comply with applicable confidentiality, disclosure, and evidentiary requirements and further orders of the Court.</p>
<div class="sh">Delivery of Reports</div>
<p>Every report under this Section shall be submitted to the Court in the manner the Court directs and shall be provided at the same time to both parties or, if represented, their attorneys, subject to any protective order or safety restriction ordered by the Court. The professional shall not communicate with the Court about the substance of the case without the same notice to the parties.</p>
<div class="sh">Incomplete Participation — Report to the Court</div>
<p>If either parent does not complete the assessments required by this Order by the Completion Deadline stated in Section 1, the appointed SA CoParents Align professional shall, within {_v(o.get('incomplete_days'), '42px')} days after that deadline, submit a Report of Incomplete Participation in the manner described above. This report is mandatory.</p>
<p>Before filing, if a parent has told the professional that the parent is unable to complete a requirement (for example, because of disability, language, lack of access to technology, safety concerns, or illness), the professional shall make reasonable efforts to offer an available accommodation or alternative format and shall document those efforts.</p>
<p style="margin-bottom:2px">The report shall identify the parent, specify the outstanding requirements, describe the professional’s contacts and any accommodations offered, and state which of the following best describes that parent’s participation, based only on information available to the professional:</p>
<ul>
<li>the parent did not respond or participate after notice;</li>
<li>the parent began but did not complete the requirements; or</li>
<li>the parent communicated an inability to complete the requirements.</li>
</ul>
<p>The report shall state only the general category of any reason a parent gave (for example, “health,” “safety,” or “technology access”) and shall not include medical, disability, or safety details unless the Court directs otherwise.</p>
<p>The professional shall report these facts without determining whether the failure was willful, intentional, justified, or constitutes contempt of Court. Such determinations remain within the exclusive authority of the Court.</p>
<p>The inability of one parent to complete the required assessments shall not automatically prevent the professional from preparing a report based on the information otherwise available, subject to the Court’s direction.</p>

<div class="keep">
<div class="h">8. Allocation of Costs</div>
<p>The costs associated with the SA CoParents Align court-ordered assessment process shall be borne by the parties as follows:</p>
<div class="opt">{_box(cost_equal)}<span><b>A. Equal Allocation:</b> The costs shall be shared equally by the parties, with Petitioner responsible for fifty percent (50%) and Respondent responsible for fifty percent (50%).</span></div>
<div class="b" style="margin-left:30px">OR</div>
<div class="opt">{_box(cost_alt)}<span><b>B. Alternative Allocation:</b> The costs shall be allocated as follows:<br>Petitioner: {_v(o.get('petitioner_percent') if cost_alt else '', '48px')}% &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp; Respondent: {_v(o.get('respondent_percent') if cost_alt else '', '48px')}% &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp; <i>(must total 100%)</i></span></div>
<div class="opt" style="margin-top:8px">{_box(o.get('cost_waiver'))}<span><b>C. Reduced or Waived Costs:</b> Based on a party’s inability to pay, costs are reduced or waived for {_v(o.get('waiver_party') if o.get('cost_waiver') else '', '210px', center=False)} as follows: {_v(o.get('waiver_terms') if o.get('cost_waiver') else '', '320px', center=False)}.</span></div>
</div>
<div class="keep">
<div class="sh">D. Retainer, Payment, and Additional Expenses (complete if applicable)</div>
<div class="opt">{_box(o.get('retainer'))}<span><b>Retainer:</b> The parties shall pay a total retainer of ${_v(o.get('retainer_amount') if o.get('retainer') else '', '95px')} to the appointed professional, in the proportions above, within {_v(o.get('retainer_days') if o.get('retainer') else '', '42px')} days of the date of this Order.</span></div>
<div class="opt">{_box(o.get('pay_deadline'))}<span><b>Payment deadline:</b> Each party shall pay the party’s allocated share of each invoice within {_v(o.get('invoice_days') if o.get('pay_deadline') else '', '42px')} days of receipt.</span></div>
<div class="opt">{_box(o.get('addl_expenses'))}<span><b>Additional expenses</b> (such as additional interviews, supplemental reports, or testimony) shall be allocated in the same proportions as above, unless otherwise ordered.</span></div>
<p style="margin-top:6px">Unless otherwise ordered by the Court, each party shall be responsible for timely payment of their allocated share of the costs. A party’s inability to pay shall not, by itself, be reported as incomplete participation under Section 7. If a party does not pay as ordered, the professional shall notify the Court and the parties and shall not suspend services on that basis without further order of the Court.</p>
</div>

<div class="keep">
<div class="h">9. Subpoenas and Disclosure</div>
<p>Nothing in this Order protects either parent from a lawful subpoena, discovery request, or Court order seeking information submitted into the SA CoParents App, including the SA CoParents App Self Journey and the SA Communication Builder. Use of the SA Communication Builder does not, by itself, create an attorney-client privilege, evidentiary privilege, or protection from disclosure otherwise required by applicable law. Any objection, privilege, or protection independently available under law remains subject to determination by the Court.</p>
</div>

<div class="keep">
<div class="h">10. Order of the Court</div>
<p><b>IT IS ORDERED</b> that the parties comply with the selected referral requirements and deadlines above, subject to applicable law, safety safeguards, and further orders of the Court.</p>
<p><b>IT IS FURTHER ORDERED</b> that the appointed SA CoParents Align professional prepare and submit the report(s) selected in Section 2 within the deadlines in Section 7.</p>
<p style="margin-top:14px">SIGNED on {_v(_date(o.get('signed_date')), '240px')}.</p>
<div class="sig"><div class="sigbox">
{signed_line}
<div class="b" style="margin-top:4px">JUDGE PRESIDING</div>
<div style="font-size:10.5pt">{escape(o.get('judge_name') or '')}</div>
</div></div>

<div style="margin-top:22px">
<div class="b" style="margin-bottom:22px">APPROVED AS TO FORM (if applicable):</div>
<div class="grid2">
<div>{_v(o.get('petitioner_name'), '100%', center=False)}<div>Petitioner / Petitioner’s Attorney</div><div>TBN {_v(o.get('petitioner_tbn'), '175px')}</div></div>
<div>{_v(o.get('respondent_name'), '100%', center=False)}<div>Respondent / Respondent’s Attorney</div><div>TBN {_v(o.get('respondent_tbn'), '175px')}</div></div>
</div></div>
</div>
{meta}
</main></body></html>"""
