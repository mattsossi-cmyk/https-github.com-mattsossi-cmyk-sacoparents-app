// Ready answers a parent can tap to add to a card question. General wording only; nothing is saved.
const both = (items) => ({ Mom: items, Dad: items });

export const READY = {
  needs: both(["stability and a predictable schedule", "to know both parents love them", "time with friends and the activities they enjoy"]),
  values: both(["kindness and honesty", "respect for others", "responsibility and hard work"]),
  commit: both(["to be on time and keep my word", "to stay calm in front of the kids", "to go to the school events and appointments I can"]),
  wellness: both(["keep the school counselor in the loop", "start therapy if their doctor recommends it", "never ask what was said in a counseling session"]),
  classes: both(["a co-parenting class", "a parent support group", "their games, recitals and school events"]),
  support: {
    Mom: ["speaking respectfully about him", "encouraging calls and visits with their dad", "sharing school news and photos with their dad"],
    Dad: ["speaking respectfully about her", "encouraging calls and visits with their mom", "sharing school news and photos with their mom"],
  },
  communicate: both(["brief, informative, friendly and firm", "calm and respectful", "focused on our child, never passed through the kids"]),
};

export const addReady = (prev, text, max) => (prev.trim() ? `${prev.trim().replace(/[.,;\s]+$/, "")}, ${text}` : text).slice(0, max);
