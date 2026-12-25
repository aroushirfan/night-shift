// The crew members, each one a tiny satellite with its own face.
const box = (inner) => `<svg viewBox="0 0 54 46" aria-hidden="true" fill="none" stroke="#37305a" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">${inner}</svg>`;
const eye = (x, y, r = 1.8) => `<circle cx="${x}" cy="${y}" r="${r}" fill="#37305a" stroke="none"/>`;
export const FACES = {
  Watcher: box(`<path d="M16 14 4 5M38 14 50 5M17 34 8 43M37 34l9 9"/><circle cx="27" cy="24" r="14" fill="#cfc4ee"/><circle cx="27" cy="23" r="7.500" fill="#fff"/>${eye(29, 23, 3.4)}<path d="M24 34q3 2 6 0"/>`),
  Checker: box(`<path d="M2 15h11v18H2zM41 15h11v18H41z" fill="#a9dcc3"/><path d="M2 24h11M41 24h11"/><rect x="15" y="10" width="24" height="28" rx="5" fill="#fff"/><circle cx="22" cy="22" r="4.500"/><circle cx="32" cy="22" r="4.500"/><path d="M26.500 22h1M24 32h6"/>${eye(22, 22, 1.4)}${eye(32, 22, 1.4)}`),
  Doubter: box(`<path d="M9 10q18 12 36 0-2 12-18 12T9 10z" fill="#f7c6b8"/><path d="M27 12V4"/><circle cx="27" cy="3.500" r="2" fill="#f7c6b8"/><rect x="16" y="21" width="22" height="20" rx="7" fill="#fff"/>${eye(23, 31)}${eye(32, 31)}<path d="M20 26.500l5 1M30 25l5-1.500M25 37q3-3 5 0"/>`),
  Boss: box(`<path d="M1 20h9v14H1zM44 20h9v14h-9zM10 27h5M39 27h5" fill="#f6d77b"/><rect x="15" y="14" width="24" height="27" rx="10" fill="#fff"/><path d="M14 15q13-13 26 0z" fill="#37305a"/><circle cx="27" cy="11" r="1.500" fill="#f6d77b" stroke="none"/>${eye(23, 26)}${eye(31, 26)}<path d="M23 33q4 3 8 0"/>`),
  Guard: box(`<path d="M27 3v5M27 8l16 5v12q0 11-16 17Q11 36 11 25V13z" fill="#a9b6ea"/>${eye(22, 23)}${eye(32, 23)}<path d="M23 31h8"/>`),
  Historian: box(`<path d="M27 36c-6-4-13-4-20-2V12c7-2 14-2 20 2 6-4 13-4 20-2v22c-7-2-14-2-20 2z" fill="#f3e3bd"/><path d="M27 14v22"/>${eye(17, 21)}${eye(37, 21)}<path d="M20 28q7 4 14 0"/>`),
  Worrier: box(`<path d="M3 22l9-5M3 31l9-2M51 22l-9-5M51 31l-9-2"/><circle cx="27" cy="25" r="15" fill="#f08a7d"/><circle cx="21" cy="23" r="4.500" fill="#fff"/><circle cx="33" cy="23" r="4.500" fill="#fff"/>${eye(21, 23.500, 1.5)}${eye(33, 23.500, 1.5)}<path d="M20 33q2-3 4 0t4 0 4 0M17 16l5-2M37 16l-5-2"/><path d="M45 6q4 5 0 7-4-2 0-7z" fill="#a9b6ea"/>`),
  Captain: box(`<path d="M4 20h9v16H4zM41 20h9v16h-9z" fill="#a9dcc3"/><rect x="13" y="16" width="28" height="26" rx="9" fill="#fff"/><path d="M10 18q17-6 34 0l-3-8q-14-8-28 0z" fill="#37305a"/><path d="M27 6.500l1.300 2.600 2.900.4-2.100 2 .5 2.900-2.600-1.400-2.600 1.400.5-2.900-2.100-2 2.900-.4z" fill="#f6d77b" stroke="none"/>${eye(22, 27)}${eye(32, 27)}<path d="M21 34q6 4 12 0"/>`),
  Lookup: box(`<rect x="12" y="8" width="30" height="32" rx="4" fill="#fff"/><path d="M18 16h18M18 23h18M18 30h10"/>`),
};
