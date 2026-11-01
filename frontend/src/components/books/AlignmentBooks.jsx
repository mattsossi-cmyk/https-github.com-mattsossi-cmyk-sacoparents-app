import { BookOpen, ExternalLink } from "lucide-react";

// The founder's Kindle titles. A title without a link (env not set) is simply not shown.
export const BOOKS = [
  { id: "book", title: "Coparent Alignment into Agreement", sub: "A Book for Co-Parents", url: process.env.REACT_APP_AIA_BOOK_URL },
  { id: "workbook", title: "Alignment into Agreement Workbook", sub: "Companion workbook", url: process.env.REACT_APP_AIA_WORKBOOK_URL },
].filter((b) => b.url);

export function AlignmentBooksCard({ testid = "books-card", className = "" }) {
  if (!BOOKS.length) return null;
  return (
    <section
      aria-labelledby={`${testid}-title`}
      data-testid={testid}
      className={`rounded-2xl border border-[#E2DAF0] bg-white p-4 shadow-sm ${className}`}
    >
      <h2 id={`${testid}-title`} className="flex items-center gap-2 text-base font-bold text-[#3D1A78]">
        <BookOpen size={18} aria-hidden="true" /> Books for this journey
      </h2>
      <p className="mt-0.5 mb-3 text-xs text-[#4B4567]">By Matt Sossi, founder of SA CoParents. Opens Amazon Kindle in a new tab.</p>
      <ul className="grid gap-2.5 sm:grid-cols-2">
        {BOOKS.map((b) => (
          <li key={b.id}>
            <a
              href={b.url}
              target="_blank"
              rel="noopener noreferrer"
              data-testid={`${testid}-${b.id}`}
              className="flex h-full min-h-[56px] items-center justify-between gap-3 rounded-2xl border border-[#E2DAF0] bg-[#FBF9FE] px-3 py-2.5 transition-colors hover:bg-[#F4EFFB]"
            >
              <span>
                <span className="block text-sm font-bold text-[#3D1A78]">{b.title}</span>
                <span className="block text-xs text-[#4B4567]">{b.sub} · Kindle</span>
              </span>
              <span className="inline-flex shrink-0 items-center gap-1 rounded-full bg-[#3D1A78] px-3 py-1.5 text-xs font-bold text-white">
                Buy <ExternalLink size={12} aria-hidden="true" />
              </span>
            </a>
          </li>
        ))}
      </ul>
    </section>
  );
}
