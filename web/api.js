// On this computer the page talks to the program. On the public page there is no program,
// so it reads the saved night from plain files instead (made by: python -m nightshift.saved).
export const ONLINE = !["localhost", "127.0.0.1"].includes(location.hostname);

const answer = (data, status = 200) => ({ ok: status < 400, status, json: async () => data });
async function file(name) {
  const r = await fetch(new URL(`../data/${name}.json`, import.meta.url));
  if (!r.ok) throw new Error(`${name} did not load`);
  return r.json();
}

export async function api(path, options) {
  if (!ONLINE) return fetch(path, options);
  if (path === "/api/night") return answer({ ...await file("demo_night"), saved_example: true, can_run: false });
  if (path === "/api/fleet") return answer(await file("saved_fleet"));
  if (path === "/api/sky") return answer({ ...await file("saved_sky"), start: new Date().toISOString() });
  if (path.endsWith("/decision")) return answer({ saved: false });
  return answer({ detail: "This only works on your own computer." }, 404);
}
