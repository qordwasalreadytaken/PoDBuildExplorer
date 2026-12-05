"use strict";

const form = document.getElementById("videoForm");
const tagsContainer = document.getElementById("tags");
const tagStatus = document.getElementById("tagStatus");
const output = document.getElementById("output");
const message = document.getElementById("message");
const urlInput = document.getElementById("url");

const today = new Date();
document.getElementById("date").value = [
  today.getFullYear(),
  String(today.getMonth() + 1).padStart(2, "0"),
  String(today.getDate()).padStart(2, "0")
].join("-");

function showTags(data) {
  if (!Array.isArray(data) || data.some(video => !video || !Array.isArray(video.tags) ||
      video.tags.some(tag => typeof tag !== "string" || !tag.trim()))) {
    throw new Error("Expected an array of videos with non-empty tag strings.");
  }
  const tags = [...new Set(data.flatMap(video => video.tags))].sort((a, b) => a.localeCompare(b));
  tagsContainer.replaceChildren();
  for (const tag of tags) {
    const label = document.createElement("label");
    const checkbox = document.createElement("input");
    checkbox.type = "checkbox";
    checkbox.name = "tag";
    checkbox.value = tag;
    label.append(checkbox, ` ${tag}`);
    tagsContainer.appendChild(label);
  }
  if (!tags.length) tagsContainer.textContent = "No existing tags found.";
  tagStatus.textContent = "";
}

async function loadTags() {
  try {
    const response = await fetch("videos.json");
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    showTags(await response.json());
  } catch (error) {
    console.error("Could not load existing tags:", error);
    tagsContainer.textContent = "Existing tags could not be loaded.";
    tagStatus.textContent = `Serve this page over HTTP to load tags from videos.json, or enter tags below. ${error.message}`;
  }
}

form.addEventListener("input", () => {
  output.value = "";
  message.textContent = "";
});

function isHttpUrl(value) {
  try {
    const url = new URL(value);
    return url.protocol === "http:" || url.protocol === "https:";
  } catch {
    return false;
  }
}

form.addEventListener("submit", event => {
  event.preventDefault();
  output.value = "";
  message.textContent = "";
  const title = document.getElementById("title").value.trim();
  const account = document.getElementById("account").value.trim();
  const url = urlInput.value.trim();
  const thumbnail = document.getElementById("thumbnail").value.trim();
  const date = document.getElementById("date").value;
  const selectedTags = [...document.querySelectorAll('input[name="tag"]:checked')].map(input => input.value);
  const newTags = document.getElementById("newTags").value.split(/\r?\n/).map(tag => tag.trim()).filter(Boolean);
  const tags = [...new Set([...selectedTags, ...newTags])];

  if (!title || !account) {
    message.textContent = "Title and account cannot be blank.";
    return;
  }
  if (!/^\d{4}-\d{2}-\d{2}$/.test(date) || Number.isNaN(Date.parse(date)) ||
      new Date(date).toISOString().slice(0, 10) !== date) {
    message.textContent = "Date must be a valid YYYY-MM-DD date.";
    return;
  }
  if (!tags.length) {
    message.textContent = "Select or enter at least one tag.";
    return;
  }
  if (!isHttpUrl(url)) {
    message.textContent = "Video URL must be an HTTP(S) URL.";
    return;
  }
  if (thumbnail && !isHttpUrl(thumbnail)) {
    message.textContent = "Thumbnail URL must be an HTTP(S) URL.";
    return;
  }

  const video = {
    title,
    class: form.elements.class.value,
    account
  };
  const character = document.getElementById("character").value.trim();
  if (character) video.character = character;
  video.date = date;
  video.tags = tags;
  const description = document.getElementById("description").value.trim();
  if (description) video.description = description;
  video.url = url;
  if (thumbnail) video.thumbnail = thumbnail;
  video.sample = false;
  output.value = `${JSON.stringify(video, null, 2)},`;
  output.select();
});

loadTags();
