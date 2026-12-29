// The page for somebody who has never seen this before.
import { FACES } from "./crew.js";

const CREW = [
  ["Watcher", "code", "Reads the whole list and picks the ones that matter."],
  ["Checker", "code", "Works out the distance again with newer data."],
  ["Historian", "code", "Remembers if these two met on earlier nights."],
  ["Worrier", "AI", "Says why you should be careful."],
  ["Doubter", "AI", "Says why it may be fine."],
  ["Boss", "AI", "Listens to both and decides."],
  ["Guard", "code", "Checks the safety rules. If the AI breaks one, the rule wins."],
  ["Captain", "AI", "Picks the three to look at first."],
];
const mark = (kind, name, text) => `<li><i class="shape ${kind}"></i><p><b>${name}</b> ${text}</p></li>`;
const word = (name, text) => `<dt>${name}</dt><dd>${text}</dd>`;

export const guidePage = () => `<h2>How to read this</h2>
  <p>Space is full of satellites and old junk. Every day a public list warns when two things will fly close to each other. There are far too many warnings to read.</p>
  <p class="line">So a small crew reads them all at night and shows you the few that matter. <b>You decide what to do.</b></p>

  <h3>What the colours mean</h3>
  <ul class="marks">
    ${mark("wake", "Wake the human.", "It is serious and it happens soon. A person must look now.")}
    ${mark("watch", "Keep watching.", "Nothing to do yet. Check again tomorrow.")}
    ${mark("letgo", "Let it go.", "Nothing to worry about.")}
  </ul>

  <h3>The Earth</h3>
  <p>The little satellites are the ones we look after. The red ones have a serious warning.</p>
  <p class="line">The dotted ring is the next seven days. It starts at “now” and goes around like a clock. Every mark on it is a warning, so you can see when it happens.</p>
  <p class="line">When you open one warning, you see two paths. Yellow is our satellite and red is the other one. Drag the slider to move them.</p>

  <h3>The pages</h3>
  <dl>
    ${word("Tonight", "The short list. Start with number 1.")}
    ${word("Close-up", "Everything about one warning. You get here when you click on one.")}
    ${word("Satellites", "All the satellites we look after. Click one to find it on the Earth.")}
    ${word("Crew log", "How much the AI was used, and how often it made a mistake.")}
  </dl>

  <h3>The words</h3>
  <dl>
    ${word("Close pass", "Two things in space fly close to each other. Almost always they miss.")}
    ${word("0.41 km apart", "How close they come. That is 410 metres.")}
    ${word("Chance of a crash", "The worst case. 1 in 2,000 is serious, because we worry when it is above 1 in 10,000.")}
    ${word("Public list and our maths", "The list gives one distance. We work it out again with newer data, so there can be two different answers.")}
  </dl>
  <p class="hint">Some pairs meet many times in a week. We count them once.</p>

  <h3>The crew</h3>
  <ol class="talk">${CREW.map(([who, kind, text]) => `<li>${FACES[who]}<div><b>${who} <span class="kind ${kind}">${kind}</span></b><p>${text}</p></div></li>`).join("")}</ol>

  <h3>Can I trust it?</h3>
  <p>Not alone. The AI can be wrong, so it can't change the safety rules and it can't move a satellite. The public data is rough too.</p>
  <button type="button" class="copy" data-go="night">Show me tonight</button>`;
