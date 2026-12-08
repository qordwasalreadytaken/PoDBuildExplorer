"use strict";

const assert = require("assert");
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const root = path.join(__dirname, "..");
const source = fs.readFileSync(path.join(root, "js/videos.js"), "utf8");
const archive = JSON.parse(fs.readFileSync(path.join(root, "videos.json"), "utf8"));

class Element {
  constructor(tag = "div") {
    this.tag = tag;
    this.children = [];
    this.textContent = "";
    this.value = "";
    this.listeners = {};
    this.classList = { toggle() {} };
  }
  appendChild(child) { this.children.push(child); return child; }
  append(...children) { this.children.push(...children); }
  replaceChildren(...children) { this.children = children; }
  setAttribute(name, value) { this[name] = value; }
  addEventListener(name, callback) { this.listeners[name] = callback; }
  querySelectorAll(tag) { return this.children.filter(child => child.tag === tag); }
  focus() {}
}

async function load(data, script = source) {
  const elements = {};
  const document = {
    getElementById(id) { return elements[id] || (elements[id] = new Element()); },
    createElement(tag) { return new Element(tag); }
  };
  elements.sort = new Element();
  elements.sort.value = "newest";
  const context = vm.createContext({
    document, URL, console,
    fetch: async () => ({ ok: true, json: async () => data })
  });
  vm.runInContext(script, context);
  await vm.runInContext("loadVideos()", context);
  return { context, elements };
}

async function main() {
  assert(archive.length > 0);
  assert(archive.every(video => !Object.prototype.hasOwnProperty.call(video, "sample")));

  const { context, elements } = await load(archive);
  const expected = archive.filter(video => !["qles", "sethy", "zardoz"].includes(video.account.trim().toLowerCase()));
  assert.strictEqual(elements.videoCount.textContent, expected.length);
  assert.strictEqual(vm.runInContext("videos.length", context), expected.length);
  assert.strictEqual(elements.status.textContent, "");

  const base = {
    title: "Test", class: "Amazon", date: "2026-12-05",
    tags: ["Visible"], url: "https://example.com/video"
  };
  const testData = [
    { ...base, account: "Visible" },
    { ...base, account: " QLES ", tags: ["Hidden only"] },
    { ...base, account: "Sethy" },
    { ...base, account: "ZARDOZ" }
  ];
  const hidden = await load(testData);
  assert.strictEqual(hidden.elements.videoCount.textContent, 1);
  assert.deepStrictEqual(hidden.elements.tagFilters.children.map(button => button.textContent), ["All tags", "Visible"]);
  hidden.elements.search.value = "qles";
  hidden.elements.search.listeners.input();
  assert.strictEqual(hidden.elements.videoCount.textContent, 0);
  assert.match(hidden.elements.status.textContent, /No videos match/);

  const allHidden = await load(testData.slice(1));
  assert.strictEqual(allHidden.elements.videoCount.textContent, 0);
  assert.strictEqual(allHidden.elements.status.textContent, "No videos have been added yet.");

  const restored = await load(testData, source.replace('"qles", "sethy", "zardoz"', '"sethy", "zardoz"'));
  assert.strictEqual(restored.elements.videoCount.textContent, 2);
  assert(restored.elements.tagFilters.children.some(button => button.textContent === "Hidden only"));

  assert.throws(() => vm.runInContext("validateVideo({title: 'Test', class: 'Amazon', account: 'a', date: '2026-12-05', tags: ['tag'], url: ''}, 0)", context), /HTTP\(S\) URL/);
  console.log("Video archive tests passed.");
}

main().catch(error => {
  console.error(error);
  process.exitCode = 1;
});
