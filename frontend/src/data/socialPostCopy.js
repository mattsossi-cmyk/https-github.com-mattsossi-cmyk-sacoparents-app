// Ready-to-paste post copy for the overview video and the teaser. LinkedIn and Facebook carry the share link; Instagram points to the bio link.
const LI_TAGS = "#FamilyLaw #Mediation #CoParenting #SanAntonio #FamilyCourt";
const FB_TAGS = "#CoParenting #SanAntonio #FamilyLaw #Mediation";
const IG_TAGS = "#coparenting #familylaw #mediation #sanantonio #familycourt #parentingcoordinator #childfocused #divorcesupport #custody #texasfamilylaw";

export const POST_COPY = {
  overview: {
    facebook: (link) => `Two parents. Two separate stories. One child at the center.

SA CoParents Align helps San Antonio family professionals start where parents already agree. Each parent answers privately, Align lines up the two perspectives, and the professional reviews and certifies every section. Nothing is automatic.

Mediators, attorneys, therapists and parenting coordinators: watch the two-minute overview and open a free professional account.
${link}

${FB_TAGS}`,
    linkedin: (link) => `Two parents. Two separate stories. One child at the center.

SA CoParents Align gives family professionals a different starting point: each parent completes a private assessment, and Align maps where they already agree before anyone argues positions. You review, edit and certify every section — nothing is automatic.

Joint Reports cover eight subjects, from general co-parenting and communication to medical, educational and psychological needs, and preparation for mediation or court.

Watch the two-minute overview: ${link}

Built for San Antonio mediators, attorneys, therapists and parenting coordinators. Free professional account.

${LI_TAGS}`,
    instagram: `Two parents. Two perspectives. One child at the center. 💜

SA CoParents Align helps family professionals start where parents already agree — each parent answers privately, the professional stays in control, and nothing is automatic.

Watch the two-minute overview → link in bio (sacoparentsalign.com/go)

${IG_TAGS}`,
  },
  teaser: {
    facebook: (link) => `"Align isn't about adding more assessments. It's about making both perspectives useful."

Under a minute on how SA CoParents Align turns two private parent assessments into one child-focused Joint Report — with the professional in control from start to finish.

Full overview and free professional account: ${link}

${FB_TAGS}`,
    linkedin: (link) => `"Align isn't about adding more assessments. It's about making both perspectives useful."

Under a minute on how SA CoParents Align turns two private parent assessments into one child-focused Joint Report — with the professional in control from start to finish.

Full overview and free professional account: ${link}

${LI_TAGS}`,
    instagram: `Start where the parents already agree. ✨

A one-minute look at SA CoParents Align — private assessments for each parent, one child-focused report, and the professional in control. Nothing is automatic.

Full overview → link in bio (sacoparentsalign.com/go)

${IG_TAGS}`,
  },
};
