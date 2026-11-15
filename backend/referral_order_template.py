"""
Server-side renderer for the Bexar County "Order of Referral to SA CoParents Align".

The text below is taken word for word from Order_of_Referral_SA_CoParents_Align_Draft.
The signed order is rendered HERE (not from the browser) so the stored copy is the
document of record. Any change to the legal text must bump TEMPLATE_VERSION.
"""

from html import escape

TEMPLATE_VERSION = "bexar-align-referral-v1"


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


CSS = """
@page { size: letter portrait; margin: 0.65in 0.75in; }
body { margin:0; background:#fff; }
.paper { font-family:"Times New Roman",Times,Georgia,serif; font-size:11.5pt; line-height:1.42; color:#000;
         max-width:8.5in; margin:0 auto; padding:0.7in 0.75in; box-sizing:border-box; }
@media print { .paper { padding:0; } }
.c { text-align:center; } .b { font-weight:bold; } .r { text-align:right; }
.blank { display:inline-block; border-bottom:1.25px solid #000; font-weight:bold; padding:0 4px 1px; }
.caption { display:grid; grid-template-columns:1fr 22px 1fr; margin:8px 0 14px; }
.div { display:flex; flex-direction:column; justify-content:space-between; align-items:center; font-weight:bold; line-height:1.15; }
h2 { text-align:center; font-size:12.5pt; text-decoration:underline; text-transform:uppercase; letter-spacing:.02em; margin:16px 0; }
.h { font-weight:bold; margin:12px 0 4px; break-after:avoid; }
.sh { font-weight:bold; margin:8px 0 2px; break-after:avoid; }
p { margin:0 0 7px; text-align:justify; }
ol { margin:0 0 8px; padding-left:28px; } li { margin-bottom:4px; }
.callout { border:1.25px solid #000; padding:10px 14px; margin:10px 0 14px; break-inside:avoid; }
.opt { display:flex; gap:8px; align-items:flex-start; margin:5px 0 5px 4px; }
.box { display:inline-flex; align-items:center; justify-content:center; width:13px; height:13px; min-width:13px;
       border:1.35px solid #000; margin-top:3px; font:bold 11px Arial,sans-serif; }
.keep { break-inside:avoid; }
.sig { margin-top:30px; display:flex; justify-content:flex-end; }
.sigbox { width:310px; text-align:center; }
.esig { border-bottom:1.25px solid #000; min-height:22px; font-style:italic; }
.grid2 { display:grid; grid-template-columns:1fr 1fr; gap:32px; }
.meta { margin-top:28px; border-top:1px solid #999; padding-top:8px; font:9pt Arial,sans-serif; color:#333; }
"""


def render_order_html(o: dict, signature: dict | None = None, document_id: str = "") -> str:
    """o = the order's `fields` dict. signature = {name, signed_at_display} once signed."""
    plural = o.get("minor_child_label") == "children"
    cost_equal = o.get("cost_option") == "equal"
    cost_alt = o.get("cost_option") == "alternative"
    district = o.get("judicial_district", "")

    signed_line = ""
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

<div class="c b" style="margin-bottom:8px">CAUSE NO. {_v(o.get('cause_number'), '240px')}</div>

<div class="caption">
  <div>
    <div class="b">IN THE INTEREST OF</div>
    <div style="margin:6px 0">{_v((o.get('child_names') or '').upper(), '100%')}</div>
    <div class="b r">{'MINOR CHILDREN' if plural else 'A MINOR CHILD'}</div>
  </div>
  <div class="div"><span>§</span><span>§</span><span>§</span><span>§</span><span>§</span></div>
  <div style="padding-left:8px">
    <div class="b">IN THE DISTRICT COURT</div>
    <div class="b" style="margin:6px 0">{_v(district, '95px')} JUDICIAL DISTRICT</div>
    <div class="b">BEXAR COUNTY, TEXAS</div>
  </div>
</div>

<h2>Order of Referral to SA CoParents Align</h2>

<p>SA CoParents Align is a child-focused system that helps parents step outside their individual positions and focus on identifying and meeting the needs of their child or children. The system identifies each parent’s perspective, areas of agreement and disagreement, and helps the SA CoParents Align professional develop a foundation for practical parenting options and resources tailored to the children’s needs.</p>

<div class="h">1. Appointment, Registration, and Participation</div>
<p>Appointed SA CoParents Align Professional: {_v(o.get('appointed_professional'), '300px', center=False)}</p>
<p>Referral Date: {_v(_date(o.get('referral_date')), '155px')} &nbsp;&nbsp;&nbsp; Completion Deadline: {_v(_date(o.get('completion_deadline')), '155px')}</p>
<p>Each parent is ORDERED to:</p>
<ol>
<li>Download and register with the SA CoParents App (or use sacoparentsalign.com on a computer).</li>
<li>Select the Court-Ordered Path.</li>
<li>Accept the invitation link provided by the appointed SA CoParents Align professional.</li>
<li>Independently complete only the assessments and documents selected by the Court below.</li>
<li>Attend any separately scheduled professional interview; review and sign each completed assessment to confirm it accurately reflects that parent’s statements.</li>
</ol>

<div class="callout">
<div class="b" style="margin-bottom:4px">Required Acknowledgments Before Starting Your Assessment</div>
<p>The Court requires each parent to read and sign three short forms before starting an assessment. Each form takes about one minute to complete.</p>
<ol>
<li><b>Confidentiality Acknowledgment</b> — Explains how your information is protected, who may see it (including your assigned professional and the Court), and what the other parent can and cannot see.</li>
<li><b>Professional Relationship Acknowledgment</b> — Explains that your court-appointed professional remains neutral, is not your therapist, counselor, or attorney, and reports to the Court.</li>
<li><b>AI Use Acknowledgment</b> — Explains that SA CoParents Align uses AI tools to help organize information. Every professional report is reviewed and finalized by your appointed professional, not by AI.</li>
</ol>
<p style="margin:0">Once all three forms have been signed and submitted, your court-ordered assessment will open.</p>
</div>

<div class="keep">
<div class="h">2. Court-Selected Assessments and Documents <i style="font-weight:normal">(check all that apply)</i></div>
<div class="opt">{_box(o.get('assess_coparenting'))}<span><b>Co-Parenting Assessment</b> — each parent identifies the child’s needs, goals, concerns, and perspectives.</span></div>
<div class="opt">{_box(o.get('assess_foundation'))}<span><b>Foundation Statement</b> — each parent describes child-focused priorities, goals, and interests.</span></div>
<div class="opt">{_box(o.get('assess_agreement'))}<span><b>Co-Parenting Agreement</b> — where safe and appropriate, explore practical commitments to improve co-parenting; no agreement is required.</span></div>
</div>

<div class="keep">
<div class="h">3. Family Violence / IPV — Referral Information <i style="font-weight:normal">(check all that apply)</i></div>
<div class="opt">{_box(o.get('fv_alleged'))}<span>One or both of the parties have alleged that family violence or intimate partner violence (IPV) has occurred.</span></div>
<div class="opt">{_box(o.get('fv_no_evidence'))}<span>No evidence of family violence or intimate partner violence (IPV) has been presented to the Court at the time of this referral.</span></div>
<p style="margin-top:4px">These selections do not constitute a judicial finding that family violence or IPV has or has not occurred. The appointed professional shall screen each parent separately for safety concerns and implement appropriate safeguards. This referral does not require direct parent-to-parent contact, override protective orders, or require participation in unsafe joint activities.</p>
</div>

<div class="keep">
<div class="h">4. Purpose and Impact of the Referral</div>
<p>Each parent may express goals, concerns, interests, and views about the child’s needs. The referral helps the professional identify areas of alignment, areas of difference, and practical child-focused options and resources. It does not require either parent to agree or surrender a contested position.</p>
</div>

<div class="keep">
<div class="h">5. Foundation Statement — Parent Review and Approval</div>
<p>Each parent’s responses to the court-ordered assessments shall be used to generate an individual draft Foundation Statement. The draft is intended to reflect that parent’s voice, including the parent’s goals for the child or children, concerns, and understanding of their needs. Each parent shall review the draft, make any necessary corrections or changes, and determine whether it accurately reflects that parent’s perspective. When satisfied, the parent shall approve and submit the Foundation Statement to the appointed SA CoParents Align professional. The approved Foundation Statements will help the professional identify areas of alignment and disagreement and develop a foundation for practical parenting options and appropriate resources directed toward meeting the children’s needs.</p>
</div>

<div class="keep">
<div class="h">5A. Co-Parenting Agreement — Parent Review and Approval</div>
<p>After both parents have reviewed, approved, and submitted their individual Foundation Statements, the appointed SA CoParents Align professional shall review the statements and prepare a proposed Co-Parenting Agreement identifying shared goals and practical parenting arrangements intended to meet the children’s needs.</p>
<p>The proposed Co-Parenting Agreement shall be provided to each parent for review. Each parent may consult with their attorney and request revisions before deciding whether to approve the agreement.</p>
<p>Any signed Co-Parenting Agreement does not waive either party’s legal rights or modify an existing Court order unless approved and adopted by the Court.</p>
</div>

<div class="h">6. Privacy, Professional Independence, and Use of Artificial Intelligence</div>
<div class="sh">A. Protection of Information</div>
<p>Information provided through the voluntary SA CoParents App Self Journey shall not be shared with the appointed SA CoParents Align professional merely because this referral has been ordered.</p>
<p>Information collected through the Court-Ordered Path shall be used for purposes authorized by the Court. Access to and disclosure of assessment information and professional reports shall be governed by applicable law, written authorizations, and Court orders. This Order does not create an independent evidentiary privilege.</p>
<div class="sh">B. Role of the Appointed Professional</div>
<p>The appointed SA CoParents Align professional serves in a neutral capacity. The professional does not represent either parent and does not provide legal advice, therapy, or counseling through this assessment process. Participation does not establish an attorney-client or therapeutic relationship; each parent may consult independent counsel.</p>
<div class="sh">C. Use of Artificial Intelligence (AI)</div>
<p>AI-assisted tools may organize information and draft assessment materials, but AI-generated material alone shall not constitute evidence or a professional finding submitted to the Court.</p>
<p><b>SA Communication Builder.</b> Parents may independently use the SA Communication Builder to develop suggested communications or responses to co-parenting questions. AI-generated responses to queries submitted through the SA Communication Builder shall not be reviewed, considered, or incorporated into the appointed SA CoParents Align professional’s assessment or report to the Court. The SA Communication Builder operates separately from the Court-Ordered Assessment process.</p>
<p><b>Professional Verification of Reports.</b> Every report submitted to the Court by the appointed SA CoParents Align professional shall include a signed verification that the professional independently prepared, reviewed, and finalized the report and that the report was not generated by AI. The professional remains responsible for all findings, conclusions, and recommendations.</p>

<div class="h">7. Creation of the SA CoParents Align Legal Report</div>
<div class="sh">Preparation of the Legal Report</div>
<p>The appointed professional shall prepare a legal report for the Court based on the available assessment information, approved Foundation Statements, and any completed Co-Parenting Agreement.</p>
<p>If one or both parents cannot complete their Foundation Statements or the parents cannot reach a Co-Parenting Agreement, the professional shall nevertheless prepare a report, to the extent supported by available information, identifying areas of alignment, areas of disagreement, and practical child-focused options and resources.</p>
<p>The report shall identify incomplete assessments or documents and resulting limitations. The professional shall not make legal determinations reserved for the Court.</p>
<p>Any submission must comply with applicable confidentiality, disclosure, and evidentiary requirements and further orders of the Court.</p>
<div class="sh">Failure to Complete Court-Ordered Assessments — Report of Noncompliance</div>
<p>In the event either parent fails or is unable to complete the assessments required by this Order within the time prescribed by the Court, the appointed SA CoParents Align professional shall file a Report of Noncompliance with the Court.</p>
<p>The report shall identify the parent who has not completed the required assessments, specify the outstanding requirements, and state the status of that parent’s participation.</p>
<p>The appointed professional shall report the noncompliance without making a determination as to whether the failure was intentional, justified, or constitutes contempt of Court. Such determinations shall remain within the exclusive authority of the Court.</p>
<p>The inability of one parent to complete the required assessments shall not automatically prevent the professional from preparing a report based on the information otherwise available, subject to the Court’s direction.</p>

<div class="keep">
<div class="h">8. Allocation of Costs</div>
<p>The costs associated with the SA CoParents Align court-ordered assessment process shall be borne by the parties as follows:</p>
<div class="opt">{_box(cost_equal)}<span><b>A. Equal Allocation:</b> The costs shall be shared equally by the parties, with Mother responsible for fifty percent (50%) and Father responsible for fifty percent (50%).</span></div>
<div class="b" style="margin-left:26px;font-size:10.5pt">OR</div>
<div class="opt">{_box(cost_alt)}<span><b>B. Alternative Allocation:</b> The costs shall be allocated as follows:</span></div>
<p style="margin-left:28px">Mother: {_v(o.get('mother_percent') if cost_alt else '', '60px')}% &nbsp;&nbsp;&nbsp;&nbsp; Father: {_v(o.get('father_percent') if cost_alt else '', '60px')}%</p>
<p>Unless otherwise ordered by the Court, each party shall be responsible for timely payment of their allocated share of the costs.</p>
</div>

<div class="keep">
<p style="margin-top:10px"><b>9. Subpoenas and Disclosure.</b> Nothing in this Order protects either parent from a lawful subpoena, discovery request, or Court order seeking information submitted into the SA Coparenting App, including SA Coparenting Self Journey, Communication Builder. Use of the SA Communication Builder does not, by itself, create an attorney-client privilege, evidentiary privilege, or protection from disclosure otherwise required by applicable law. Any objection, privilege, or protection independently available under law remains subject to determination by the Court.</p>
</div>

<div class="keep">
<div class="h">10. Order of the Court</div>
<p>IT IS ORDERED that the parties comply with the selected referral requirements and deadlines above, subject to applicable law, safety safeguards, and further orders of the Court.</p>
<p style="margin-top:18px">SIGNED on {_v(_date(o.get('signed_date')), '210px')}.</p>
<div class="sig"><div class="sigbox">
{signed_line}
<div class="b" style="margin-top:4px">JUDGE PRESIDING</div>
<div style="font-size:10.5pt">{escape(o.get('judge_name') or '')}</div>
</div></div>

<div style="margin-top:20px">
<div class="b" style="margin-bottom:22px">APPROVED AS TO FORM (if applicable):</div>
<div class="grid2">
<div>{_v(o.get('petitioner_name'), '100%', center=False)}<div>Petitioner/Petitioner’s Attorney</div><div>TBN {_v(o.get('petitioner_tbn'), '165px')}</div></div>
<div>{_v(o.get('respondent_name'), '100%', center=False)}<div>Respondent/Respondent’s Attorney</div><div>TBN {_v(o.get('respondent_tbn'), '165px')}</div></div>
</div></div>
</div>
{meta}
</main></body></html>"""
