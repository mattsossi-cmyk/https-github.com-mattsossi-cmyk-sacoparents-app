import { Link } from 'react-router-dom';

const PURPLE = '#3D1A78';
const FOUNDATION_HREF = '/dashboard?open=foundation';

const CSS = `
@keyframes sjrCelebrateIn { from { opacity: 0; transform: translateY(12px) scale(.97); } to { opacity: 1; transform: none; } }
@keyframes sjrCelebratePop { 0% { transform: scale(.4) rotate(-12deg); } 60% { transform: scale(1.15) rotate(6deg); } 100% { transform: none; } }
.sjr-celebrate { animation: sjrCelebrateIn .45s ease-out both; }
.sjr-celebrate-icon { display: inline-block; animation: sjrCelebratePop .7s .15s ease-out both; }
.sjr-celebrate-btn { transition: transform .15s ease, background-color .15s ease; }
.sjr-celebrate-btn:hover { background-color: #2C1259 !important; transform: translateY(-1px); }
@media (prefers-reduced-motion: reduce) { .sjr-celebrate, .sjr-celebrate-icon { animation: none; } }
@media print { .sjr-celebrate { display: none !important; } }
`;

// Shown once every Self Journey page is finished, with one clear next step.
export function JourneyCelebration({ testid = 'sjr-celebration' }) {
  return (
    <section role="status" className="sjr-celebrate" style={st.box} data-testid={testid}>
      <style>{CSS}</style>
      <div style={{ fontSize: 44, lineHeight: 1 }} aria-hidden="true">
        <span className="sjr-celebrate-icon">🎉</span>
      </div>
      <h2 style={st.title} data-testid={`${testid}-title`}>You finished all 4 pages</h2>
      <p style={{ margin: '0 0 14px' }}>
        You took an honest look at yourself, your child and your family. That is real work, and your child benefits from it.
      </p>
      <p style={st.label}>Your next step</p>
      <Link to={FOUNDATION_HREF} className="sjr-celebrate-btn" style={st.btn} data-testid={`${testid}-foundation`}>
        Create a Foundation Statement →
      </Link>
      <p style={st.small}>
        A short statement of what you want for your child. It becomes the base for every agreement that follows. You'll sign in to save it.
      </p>
    </section>
  );
}

const st = {
  box: { background: '#FFF8E6', border: '2px solid #E8B64A', borderRadius: 16, padding: '20px 16px', margin: '0 0 18px', textAlign: 'center', color: '#1F1A2E' },
  title: { color: PURPLE, fontSize: 24, lineHeight: 1.25, margin: '10px 0 6px' },
  label: { margin: '0 0 8px', fontWeight: 700, color: PURPLE, fontSize: 14, textTransform: 'uppercase', letterSpacing: '.06em' },
  btn: { display: 'block', textAlign: 'center', background: PURPLE, color: '#FFFFFF', borderRadius: 10, padding: '14px 16px', fontWeight: 700, fontSize: 17, textDecoration: 'none', margin: '0 0 10px' },
  small: { margin: 0, fontSize: 14, color: '#4B4567' },
};
