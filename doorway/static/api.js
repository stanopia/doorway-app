// Talks to the Flask app. The live demo swaps this file for one that keeps
// everything in the visitor's own browser.

export const demo = false;

async function send(method, path, data) {
  let answer;
  try {
    answer = await fetch(path, {
      method,
      headers: { 'X-Doorway': '1', ...(data && { 'Content-Type': 'application/json' }) },
      body: data && JSON.stringify(data),
    });
  } catch {
    throw new Error("Doorway isn't answering. Is it still running?");
  }
  if (answer.status === 401) {
    location.href = 'login';
    return new Promise(() => {}); // the page is leaving
  }
  const out = await answer.json().catch(() => ({}));
  if (!answer.ok) throw new Error(out.error || 'Something went wrong. Try again.');
  return out;
}

export const street = () => send('GET', 'api/street');
export const add = data => send('POST', 'api/businesses', data);
export const check = id => send('POST', `api/businesses/${id}/check`);
export const edit = (id, data) => send('PATCH', `api/businesses/${id}`, data);
export const remove = id => send('DELETE', `api/businesses/${id}`);
export const addVisit = (id, data) => send('POST', `api/businesses/${id}/visits`, data);
export const removeVisit = (id, visit) => send('DELETE', `api/businesses/${id}/visits/${visit}`);
