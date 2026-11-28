// Plain-language facts for the "What professionals can see" page and the in-app sharing notices.
// Keep every line true to how the app works today. `review: true` = wording pending attorney review.

export const PROS_PAGE_PATH = "/what-professionals-see";

// Single switch: set to false once the attorney approves this wording (hides the draft label and review tags).
export const ATTORNEY_REVIEW_PENDING = false;

// Case invitations and court codes are the one exception to "nothing leaves until you send it". Keep it first.
export const CASE_EXCEPTION =
  "The one exception is a case invitation or court code you accept. The professional then sees whether each requested step is not started, in progress or done, with dates. They do not see your answers.";

// How Self Journey safety answers are handled today (named safety reviewers only; nothing kept when no review is needed).
export const SAFETY_REVIEW_LINE =
  "If the safety check in your Self Journey needs a review, your answers are kept in SA CoParents and seen only by named SA CoParents safety reviewers. They are never shared with your co-parent or professionals, never emailed, and never sent to AI or to SA CoParents Align. If no review is needed, your answers are not kept.";

export const BACKUP_PERIODS =
  "hourly and daily copies after 7 days, weekly copies after 4 weeks, and monthly and yearly copies after up to 12 months";

export const AI_PROVIDERS_LINE = "Our AI providers are OpenAI and Anthropic. They may not use your information to train their models.";

export const SHORT_VERSION = [
  "Nothing goes to a professional until you pick who gets it, pick what they get, and send or share it.",
  "Co-parenting results reach a professional only after both parents finish.",
  "Self-Assessment answers, Guide chats and journal entries never go to professionals.",
  "Safety answers you give on SA CoParents Align stay on Align. Older safety answers stay in your account, hidden, and are never shared, emailed or sent to AI.",
  SAFETY_REVIEW_LINE,
  "SA CoParents does not keep your child's medical, educational or psychological records or documents. It saves only the answers you type.",
];

export const METHODS = [
  {
    key: "secure-document",
    icon: "fa-envelope-circle-check",
    title: "Documents you send by email",
    lead: "For example your Child Needs report, Journey certificate or Foundation Statement.",
    points: [
      "The email holds no document, only your name and a notice that a document is waiting.",
      "The recipient enters a one-time code sent to their address to open a private page.",
      "The link lasts 7 days, and you can cancel it before it is opened on the Shared with professionals page.",
      "Once downloaded, a copy cannot be recalled.",
    ],
  },
  {
    key: "invitation",
    icon: "fa-user-shield",
    title: "Inviting a professional to view reports",
    lead: "From Share with a professional.",
    points: [
      "You choose the professional and which finished reports they can see.",
      "Access is view-only or view-and-download. It lasts 7, 30, 60 or 90 days, and you can turn it off at any time.",
      "You are told when they first open a report.",
      "Raw answers, your journal, Guide chats, drafts and safety answers are never included.",
    ],
  },
  {
    key: "share-link",
    icon: "fa-link",
    title: "Share links you copy yourself",
    lead: "Some PDFs, like your Foundation Statement or a progress report, can be shared as a link.",
    points: [
      "Anyone with the link, and its passphrase if you set one, can open it until it expires after 7 or 30 days.",
      "Treat a link like a key.",
    ],
  },
  {
    key: "joint",
    icon: "fa-people-arrows",
    title: "Joint reports with your co-parent",
    lead: "Comparisons and joint reports.",
    points: [
      "These exist only after both parents agree to compare.",
      "They never include either parent's safety answers. The only safety line is \"Safety step: completed on SA CoParents Align\" or \"Safety step: see SA CoParents Align.\"",
    ],
  },
  {
    key: "case",
    icon: "fa-briefcase",
    title: "When a professional invites you to a case",
    lead: "A mediator or attorney can start a case and invite you, or give you a court code.",
    points: [
      "Nothing transfers until you accept the invitation or enter the code.",
      "The professional sees step status and dates, not answers.",
      "Shared results arrive after both parents finish.",
      "Self-Assessment answers are never shared.",
    ],
  },
];

export const ALIGN_SECTION = {
  lead: "Align is the companion site professionals use. It can read your information only after you link accounts with a link code. Then it receives:",
  points: [
    "your Situation Snapshot and Special Needs summaries;",
    "your Foundation Statement, only when you tap Share with Align: your step-by-step Foundation Statement or your Mother's or Father's Foundation Statement card. From a signed Mother's or Father's Foundation Statement, only your proposals for both homes are sent, never the private parts;",
    "your Communication Style answers, only with your consent. Assigned professionals can see them, and administrators can when needed. Change this consent on your Account page.",
  ],
  after: "Align never receives your co-parent's information or your saved safety answers. Unlinking on your Account page stops Align's access until you use a new code. Deleting your SA CoParents account does not delete your Align account; delete that on Align.",
};

export const COURT_POINTS = [
  "SA CoParents does not file or send anything to a court. A document becomes visible to a court only if a person files or provides it.",
  "Court-facing documents (the Complete Coparenting Report, the court checklist and joint reports) show only the standard safety line.",
  "Parallel Parenting Court-Order Notes list your choices for comparison with a court order; you download them yourself.",
  "Court-facing PDFs state that they are a parent's own reflection, not an evaluation or legal advice.",
];

// "Assessment by assessment" table on the page. Ids match SHARING_NOTICES so in-app links land on the right row.
export const ASSESSMENT_TABLE = [
  { id: "self-assessment", name: "Self-Assessment", who: "Only you. Under a case invitation, a professional may see that a requested step is done and when.", ai: "The text needed for tips and Guide questions" },
  { id: "communication-builder", name: "Communication Builder", who: "Only you. Nothing is sent to your co-parent; you copy and send messages yourself.", ai: "Your draft, when you tap Get suggested wording. Remove names and sensitive details first." },
  { id: "child-needs", name: "Educational, Medical and Mental Health", who: "Only you, until you tick finished forms to send to a provider you accepted", ai: "Guide questions" },
  { id: "parallel-parenting", name: "Parallel Parenting", who: "Only you. Only step status leaves, under a case invitation.", ai: "The question and current step, for Guide or tips" },
  { id: "safety-check", name: "Safety step", who: "If your Self Journey safety check needs a review, only named SA CoParents safety reviewers; otherwise your answers aren't kept. Answers given on SA CoParents Align stay there. Older answers are never shown, shared or emailed.", ai: "Nothing" },
  { id: "foundation-statement", name: "Foundation Statement", who: "Only you, until you download, email, link it, add it to a professional invitation or share it with Align. It may be part of joint results.", ai: "Your answers, when you use guided help" },
];

// Shown inside each assessment and repeated on the page under "Assessment by assessment".
export const SHARING_NOTICES = {
  "self-assessment": {
    title: "Self-Assessment",
    stays: "Your answers, scores, reflections and goals are private to your account.",
    leaves: "Your answers are never shared with a professional. If you accepted a professional's case invitation or court code and they asked for this step, they see only whether it's done and the date. You can download your own PDF.",
    ai: "If you ask for a tip or use the Guide, the text needed for that reply goes to our AI provider to write it.",
  },
  "communication-builder": {
    title: "Communication Builder",
    stays: "Your drafts and saved messages stay in your account.",
    leaves: "Nothing is sent to your co-parent. You copy the message and send it yourself.",
    ai: "When you tap Get suggested wording, your draft goes to our AI provider to suggest calmer wording. Leave out names and sensitive details.",
  },
  "child-needs": {
    title: "Educational, Medical and Mental Health",
    stays: "Your answers are private to your account. SA CoParents doesn't keep your child's records or documents.",
    leaves: "Only the finished forms you tick are sent, and only to a professional who accepted your invitation, when you tap Send to a provider. If you accepted a professional's case invitation or court code and they asked for this step, they also see whether it's done and the date.",
    ai: "If you ask the Guide, your question goes to our AI provider to answer it.",
  },
  "parallel-parenting": {
    title: "Parallel Parenting",
    stays: "Your plan choices and notes are private to your account.",
    leaves: "Nothing is sent from here, apart from one exception: if you accepted a professional's case invitation or court code and they asked for this step, they see whether it's done and the date. You can download your plan or Court-Order Notes PDF yourself.",
    ai: "If you ask the Guide or for a tip, your question and the step you're on go to our AI provider.",
  },
  "safety-check": {
    title: "Safety step",
    stays: SAFETY_REVIEW_LINE + " Safety answers you give on SA CoParents Align stay on Align.",
    leaves: "Older safety answers stay in your account, hidden, and are never shown, shared or emailed. Reports say only \"Safety step: completed on SA CoParents Align\" or \"Safety step: see SA CoParents Align\".",
    ai: "Safety answers are never sent to our AI provider.",
  },
  "foundation-statement": {
    title: "Foundation Statement",
    stays: "Private until you share it.",
    leaves: "You can download it, email it, copy a share link, or include it when you invite a professional. If you link your account to SA CoParents Align, Align can read it. In a professional's joint case, it can be part of the shared co-parenting results that reach them after both parents finish.",
    ai: "If you use guided help, your answers go to our AI provider to draft wording.",
  },
};
