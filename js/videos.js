"use strict";

const classOrder = ["Amazon", "Assassin", "Barbarian", "Druid", "Necromancer", "Paladin", "Sorceress"];
const classIcons = {
  Amazon: "cama.png",
  Assassin: "casn.png",
  Barbarian: "cbar.png",
  Druid: "cdru.png",
  Necromancer: "cnec.png",
  Paladin: "cpal.png",
  Sorceress: "csor.png"
};
const selectedClasses = new Set();
const selectedTags = new Set();
const sections = document.getElementById("videoSections");
const status = document.getElementById("status");
let videos = [];
let loaded = false;

function isHttpUrl(value) {
  try {
    const url = new URL(value);
    return url.protocol === "https:" || url.protocol === "http:";
  } catch {
    return false;
  }
}

function validateVideo(video, index) {
  const fail = message => { throw new Error(`Video ${index + 1}: ${message}`); };
  if (!video || typeof video !== "object" || Array.isArray(video)) fail("expected an object");
  if (typeof video.title !== "string" || !video.title.trim()) fail("title is required");
  if (!classOrder.includes(video.class)) fail("unknown class");
  if (typeof video.account !== "string" || !video.account.trim()) fail("account is required");
  if (typeof video.date !== "string" || !/^\d{4}-\d{2}-\d{2}$/.test(video.date) ||
      Number.isNaN(Date.parse(video.date)) || new Date(video.date).toISOString().slice(0, 10) !== video.date) fail("date must be a valid YYYY-MM-DD date");
  if (!Array.isArray(video.tags) || !video.tags.length || video.tags.some(tag => typeof tag !== "string" || !tag.trim())) fail("at least one non-empty tag is required");
  if (video.sample !== undefined && typeof video.sample !== "boolean") fail("sample must be true or false");
  if (!(video.sample && video.url === "") && (typeof video.url !== "string" || !isHttpUrl(video.url))) fail("url must be an HTTP(S) URL");
  for (const field of ["character", "description"]) {
    if (video[field] !== undefined && typeof video[field] !== "string") fail(`${field} must be a string`);
  }
  if (video.thumbnail !== undefined && (typeof video.thumbnail !== "string" || !isHttpUrl(video.thumbnail))) fail("thumbnail must be an HTTP(S) URL");
}

function element(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

function link(url, text, className) {
  const node = element("a", className, text);
  node.href = url;
  node.target = "_blank";
  node.rel = "noopener noreferrer";
  return node;
}

function thumbnailUrl(video) {
  if (video.thumbnail) return video.thumbnail;
  if (!video.url) return "";
  const url = new URL(video.url);
  const host = url.hostname.toLowerCase();
  let id = "";
  if (host === "youtu.be") id = url.pathname.slice(1).split("/")[0];
  else if (host === "youtube.com" || host === "www.youtube.com" || host === "m.youtube.com") {
    const match = url.pathname.match(/^\/(?:shorts|embed|live)\/([^/]+)/);
    id = url.pathname === "/watch" ? url.searchParams.get("v") : match && match[1];
  }
  return id && /^[\w-]{11}$/.test(id) ? `https://i.ytimg.com/vi/${id}/hqdefault.jpg` : "";
}

function thumbnailPlaceholder(video) {
  if (video.sample) return `Placeholder sample video, we need real ${video.class} content!!`;
  const host = new URL(video.url).hostname.toLowerCase();
  if (host === "reddit.com" || host.endsWith(".reddit.com") || host === "redd.it") return "Reddit Post";
  if (host === "twitch.tv" || host.endsWith(".twitch.tv")) return "Twitch Video";
  return "Community video";
}

function makeCard(video) {
  const card = element("article", "video-card");
  const thumb = video.url ? link(video.url, undefined, "thumbnail") : element("div", "thumbnail");
  if (video.url) thumb.setAttribute("aria-label", `Watch ${video.title} (opens in a new tab)`);
  const imageUrl = thumbnailUrl(video);
  const fallback = element("span", "thumbnail-placeholder", thumbnailPlaceholder(video));
  thumb.appendChild(fallback);
  if (imageUrl) {
    const image = element("img");
    image.alt = "";
    image.loading = "lazy";
    image.addEventListener("error", () => image.remove());
    image.src = imageUrl;
    thumb.appendChild(image);
  }
  if (video.url) thumb.appendChild(element("span", "play", "▶"));
  card.appendChild(thumb);

  const body = element("div", "card-body");
  const title = element("h4");
  if (video.url) title.appendChild(link(video.url, video.title));
  else title.textContent = video.title;
  body.appendChild(title);
  const meta = element("p", "meta", "By ");
  if (video.sample) meta.append(video.account);
  else meta.appendChild(link(`https://beta.pathofdiablo.com/account/${encodeURIComponent(video.account)}`, video.account));
  meta.append(` · ${new Date(`${video.date}T00:00:00Z`).toLocaleDateString("en-US", {year: "numeric", month: "short", day: "numeric", timeZone: "UTC"})}`);
  if (video.character) {
    meta.append(" · ");
    if (video.sample) meta.append(video.character);
    else meta.appendChild(link(`https://beta.pathofdiablo.com/armory/?name=${encodeURIComponent(video.character)}`, video.character));
  }
  body.appendChild(meta);
  const tags = element("div", "tags");
  video.tags.forEach(tag => tags.appendChild(element("span", "tag", tag)));
  body.appendChild(tags);
  if (video.description) body.appendChild(element("p", "description", video.description));
  const foot = element("div", "card-foot");
  if (video.sample) foot.appendChild(element("span", "sample-label", "Example entry — replace with a real video"));
  else foot.appendChild(link(video.url, "Watch video ↗"));
  body.appendChild(foot);
  card.appendChild(body);
  return card;
}

function renderFilters(containerId, values, selected, allLabel) {
  const container = document.getElementById(containerId);
  container.replaceChildren();
  const addButton = (label, value) => {
    const button = element("button", "tag", label);
    button.type = "button";
    const active = value === "" ? selected.size === 0 : selected.has(value);
    button.classList.toggle("active", active);
    button.setAttribute("aria-pressed", String(active));
    button.addEventListener("click", () => {
      if (!value) selected.clear();
      else if (selected.has(value)) selected.delete(value);
      else selected.add(value);
      renderFilters(containerId, values, selected, allLabel);
      container.querySelectorAll("button")[value ? values.indexOf(value) + 1 : 0].focus();
      render();
    });
    container.appendChild(button);
  };
  addButton(allLabel, "");
  values.forEach(value => addButton(value, value));
}

function render() {
  if (!loaded) return;
  const query = document.getElementById("search").value.trim().toLowerCase();
  const sort = document.getElementById("sort").value;
  const filtered = videos.filter(video =>
    (!selectedClasses.size || selectedClasses.has(video.class)) &&
    (!selectedTags.size || video.tags.some(tag => selectedTags.has(tag))) &&
    [video.title, video.account, video.character || "", video.description || "", video.class, ...video.tags].join(" ").toLowerCase().includes(query)
  );
  filtered.sort((a, b) => sort === "title" ? a.title.localeCompare(b.title) : b.date.localeCompare(a.date) || a.title.localeCompare(b.title));
  sections.replaceChildren();
  for (const className of classOrder) {
    const items = filtered.filter(video => video.class === className);
    if (!items.length) continue;
    const section = element("section");
    const heading = element("h2", "section-break");
    const label = element("span", "", className + " ");
    const icon = element("img", "class-icon");
    icon.src = `images/${classIcons[className]}`;
    icon.alt = "";
    label.append(" ");
    label.appendChild(element("small", "", `(${items.length})`));
    label.appendChild(icon);
    heading.appendChild(label);
    section.appendChild(heading);
    const grid = element("div", "video-grid");
    items.forEach(video => grid.appendChild(makeCard(video)));
    section.appendChild(grid);
    sections.appendChild(section);
  }
  document.getElementById("videoCount").textContent = filtered.length;
  status.textContent = filtered.length ? "" : videos.length ? "No videos match those filters. Try another search, class, or tag." : "No videos have been added yet.";
}

async function loadVideos() {
  try {
    const response = await fetch("videos.json");
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    const data = await response.json();
    if (!Array.isArray(data)) throw new Error("Expected an array of videos");
    data.forEach(validateVideo);
    videos = data;
    loaded = true;
    const tags = [...new Set(videos.flatMap(video => video.tags))].sort((a, b) => a.localeCompare(b));
    renderFilters("classFilters", classOrder, selectedClasses, "All classes");
    renderFilters("tagFilters", tags, selectedTags, "All tags");
    render();
  } catch (error) {
    console.error("Could not load videos.json:", error);
    status.textContent = `Unable to load videos. ${error.message}`;
  }
}

document.getElementById("search").addEventListener("input", render);
document.getElementById("sort").addEventListener("change", render);
loadVideos();
