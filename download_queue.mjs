import { readFile, appendFile, mkdir, readdir, link, mkdtemp, rename, rm, stat } from "node:fs/promises";
import { execFileSync } from "node:child_process";
import { fileURLToPath } from "node:url";
import { resolve, join } from "node:path";
import { setTimeout as sleep } from "node:timers/promises";

const [libraryPath, outputPath = fileURLToPath(new URL("./Music Archive/", import.meta.url)), mappingPath] = process.argv.slice(2);
if (!libraryPath) {
  console.error("Usage: node download_queue.mjs 'Your Library.json' [OUTPUT_DIR] [source-links.json]");
  process.exit(2);
}

const readJson = async path => JSON.parse((await readFile(path, "utf8")).replace(/^\uFEFF/, ""));
const { tracks } = await readJson(libraryPath);
const sources = mappingPath ? await readJson(mappingPath) : {};
const output = resolve(outputPath);
await mkdir(output, { recursive: true });
const singleFallbacks = await readJson(join(output, "single-fallbacks.json")).catch(error => {
  if (error.code !== "ENOENT") throw error;
  return {};
});

const endpoint = "http://127.0.0.1:9222";
const request = async (path, options) => {
  const response = await fetch(endpoint + path, options);
  if (!response.ok) throw new Error(`Chrome returned HTTP ${response.status}`);
  return response.json();
};
async function connect(url) {
  const socket = new WebSocket(url);
  await new Promise((resolve, reject) => {
    socket.addEventListener("open", resolve, { once: true });
    socket.addEventListener("error", reject, { once: true });
  });
  return socket;
}

let sequence = 0;
function send(socket, method, params) {
  return new Promise((resolve, reject) => {
    const id = ++sequence;
    const timer = setTimeout(() => {
      socket.removeEventListener("message", receive);
      reject(new Error(`Chrome did not respond to ${method}`));
    }, 10000);
    function receive(event) {
      const message = JSON.parse(event.data);
      if (message.id !== id) return;
      clearTimeout(timer);
      socket.removeEventListener("message", receive);
      if (message.error) reject(new Error(message.error.message));
      else resolve(message.result);
    }
    socket.addEventListener("message", receive);
    socket.send(JSON.stringify({ id, method, params }));
  });
}


const browser = await connect((await request("/json/version")).webSocketDebuggerUrl);
let targetId;
let browserContextId;
let socket;
try {
  if (process.env.DOWNLOAD_ISOLATED_CONTEXT === "1") {
    ({ browserContextId } = await send(browser, "Target.createBrowserContext", {}));
  }
  ({ targetId } = await send(browser, "Target.createTarget", { url: "about:blank", background: true,
    ...(browserContextId ? { browserContextId } : {}) }));
  const tab = (await request("/json/list")).find(item => item.id === targetId);
  if (!tab) throw new Error("Chrome did not expose the background tab");
  socket = await connect(tab.webSocketDebuggerUrl);
  const cdp = (method, params) => send(socket, method, params);

  async function evaluate(expression) {
    const response = await cdp("Runtime.evaluate", { expression, returnByValue: true, userGesture: true });
    if (response.exceptionDetails) throw new Error("Lucida page evaluation failed");
    return response.result.value;
  }

  const seen = new Set();
  for (const track of tracks) {
    const id = /^(?:spotify|local):track:([A-Za-z0-9]{22})$/.exec(track.uri)?.[1];
    if (!id || seen.has(id)) continue;
    seen.add(id);
    const label = `${track.artist} — ${track.track}`;
    const artist = String(track.artist ?? "").replace(/[\x00-\x1f/\\:]/g, "_").trim();
    const album = String(track.album ?? "").replace(/[\x00-\x1f/\\:]/g, "_").trim();
    const folder = join(output, artist && !/^\.+$/.test(artist) ? artist : "Unknown Artist",
      album && !/^\.+$/.test(album) ? album : "");
    await mkdir(folder, { recursive: true });
    const destination = join(folder, `${id}.flac`);
    const existing = await stat(destination).catch(error => {
      if (error.code !== "ENOENT") throw error;
      return null;
    });
    let best = existing ? probe(destination) : null;
    const configured = sources[id];
    const priority = ["open.qobuz.com", "play.qobuz.com", "tidal.com",
      "music.amazon.com", "www.deezer.com", "deezer.com", "open.spotify.com"];
    const links = [...new Set([configured ?? []].flat())];
    const candidates = [];
    for (const linkUrl of links) {
      const source = URL.canParse(linkUrl) ? new URL(linkUrl) : null;
      if (source?.protocol !== "https:" || source.port || source.username || source.password ||
          !priority.includes(source.hostname) ||
          !/^\/(?:[a-z]{2}\/|browse\/)?tracks?\/[^/]+\/?$/.test(source.pathname)) {
        console.error(`Unsupported source for ${label}: ${linkUrl}`);
        continue;
      }
      candidates.push(source);
    }
    const preferredHost = process.env.DOWNLOAD_PREFERRED_HOST;
    const sourceRank = source => source.hostname === preferredHost ? -1 : priority.indexOf(source.hostname);
    candidates.sort((a, b) => sourceRank(a) - sourceRank(b));
    for (const source of candidates) {
      if (best?.bits >= 24) break;
      const configuredService = process.env.DOWNLOAD_SERVICE;
      const services = ["Lucida", "DoubleDouble"].includes(configuredService) ? [configuredService] : source.hostname.endsWith(".qobuz.com")
        ? ["DoubleDouble", "Lucida"] : ["Lucida", "DoubleDouble"];
      for (const service of services) {
        const staging = await mkdtemp(join(folder, ".download-"));
        try {
          let file;
          for (let retry = 0; retry < 2; retry++) {
            try {
              file = await download(source, service, staging);
              break;
            } catch (error) {
              if (retry === 1 || /CAPTCHA|security verification/i.test(error.message)) throw error;
              console.error(`Retrying ${label} via ${service}: ${error.message}`);
              await sleep(5000);
            }
          }
          let quality = probe(file);
          const originalAlbum = quality?.album;
          const fallback = singleFallbacks[id];
          const matchingAlbum = [track.album, ...(track.expected_albums ?? [])].map(normalize).includes(quality?.album);
          const matchingRecording = Boolean(fallback?.isrc && quality?.isrc === fallback.isrc);
          const allowedSingle = Boolean(fallback && quality?.album &&
            (quality.releaseType === "single" || quality.album === quality.title ||
             (fallback.releases ?? []).map(normalize).includes(quality.album)));
          if (!quality || ![track.track, ...(track.expected_titles ?? [])].map(normalize).includes(quality.title) ||
              ![track.artist, ...(track.expected_artists ?? [])].map(normalize).includes(quality.artist) ||
              (track.album && !matchingAlbum && !matchingRecording && !allowedSingle)) {
            throw new Error("Expected a FLAC with matching title, artist and album; received " +
              JSON.stringify(quality && { title: quality.title, artist: quality.artist, album: quality.album, isrc: quality.isrc }));
          }
          if (!best || quality.bits > best.bits ||
              (quality.bits === best.bits && quality.rate > best.rate)) {
            if (!matchingAlbum && matchingRecording) {
              const tagged = join(staging, ".album-tags.flac");
              execFileSync("ffmpeg", ["-nostdin", "-v", "error", "-i", file, "-map", "0",
                "-c", "copy", "-metadata", `album=${track.album}`, "-metadata", `track=${fallback.position}`,
                "-metadata", "tracktotal=", "-metadata", "totaltracks=", "-metadata", "releasetype=",
                tagged]);
              quality = probe(tagged);
              if (quality?.album !== normalize(track.album)) throw new Error("Album tag verification failed");
              file = tagged;
            }
            if (best) await rename(file, destination);
            else await link(file, destination);
            best = quality;
            await appendFile(join(output, "downloads.jsonl"), JSON.stringify({
              at: new Date().toISOString(), id, artist: track.artist, title: track.track,
              album: track.album, file: destination, source: source.href, service, ...quality,
              country: process.env.DOWNLOAD_COUNTRY ?? "auto",
              ...(!matchingAlbum ? { originalAlbum } : {}),
            }) + "\n");
            console.log(`Saved: ${label} — ${best.bits} bit / ${best.rate} Hz, cover=${best.cover}, lyrics=${best.lyrics}`);
          }
        } catch (error) {
          console.error(`${label} | ${service} | ${source.hostname}: ${error.message}`);
          await appendFile(join(output, "attempts.jsonl"), JSON.stringify({
            at: new Date().toISOString(), id, service, source: source.href, error: error.message,
            country: process.env.DOWNLOAD_COUNTRY ?? "auto",
          }) + "\n");
          if (/CAPTCHA|security verification/i.test(error.message)) throw error;
        } finally {
          await rm(staging, { recursive: true, force: true });
        }
        if (best?.bits >= 24) break;
      }
    }
    await appendFile(join(output, "results.jsonl"), JSON.stringify({
      at: new Date().toISOString(), id, artist: track.artist, title: track.track,
      album: track.album, quality: best, status: best ? "saved" : "pending",
    }) + "\n");
    if (!(best?.bits >= 24)) {
      console.error(`Hi-Res pending: ${label} (${id})`);
      process.exitCode = 1;
    }
  }

  async function download(source, service, staging) {
    const doubleDouble = service === "DoubleDouble";
    const origin = doubleDouble ? "https://eu.doubledouble.top" : "https://lucida.to";
    const url = doubleDouble ? origin + "/" : origin + "/?" +
      new URLSearchParams({ url: source.href, country: process.env.DOWNLOAD_COUNTRY ?? "auto" });
    if (browserContextId) {
      await send(browser, "Browser.setDownloadBehavior", { behavior: "allow", downloadPath: staging, browserContextId });
    } else {
      await cdp("Page.setDownloadBehavior", { behavior: "allow", downloadPath: staging });
    }
    await cdp("Page.navigate", { url });

    let clicked = false;
    for (let attempt = 0; attempt < 30 && !clicked; attempt++) {
      await sleep(1000);
      const result = await evaluate(`(() => {
        if (location.origin !== ${JSON.stringify(origin)}) return "wait";
        const message = document.body?.innerText ?? "";
        if (/performing security verification|verify you are human|checking your browser/i.test(message)) return "security";
        if (/please complete the captcha/i.test(message)) return "captcha";
        if (/could not initialize request|uh-oh!/i.test(message)) return "blocked";
        if (${doubleDouble}) {
          const input = document.querySelector("#dl-input");
          const button = document.querySelector("#dl-button");
          const external = document.querySelector("#external");
          const privacy = document.querySelector("#private");
          if (!input || !button || button.disabled || !external || !privacy) return "wait";
          if (external.checked) external.click();
          if (!privacy.checked) privacy.click();
          input.value = ${JSON.stringify(source.href)};
          input.dispatchEvent(new Event("input", { bubbles: true }));
          button.click();
          return "clicked";
        }
        if (new URLSearchParams(location.search).get("url") !== ${JSON.stringify(source.href)}) return "wait";
        const button = Array.from(document.querySelectorAll("button")).find(
          item => item.textContent.trim().toLowerCase() === "download track" && !item.disabled
        );
        if (!button) return "wait";
        button.click();
        return "clicked";
      })()`);
      if (result === "captcha") throw new Error("CAPTCHA requires user action");
      if (result === "security") throw new Error("Site security verification requires user action");
      if (result === "blocked") throw new Error("Service error");
      clicked = result === "clicked";
    }
    if (!clicked) throw new Error("No download button");

    for (let attempt = 0; attempt < 100; attempt++) {
      await sleep(2000);
      const files = await readdir(staging);
      const finished = files.find(name => !name.startsWith(".") && name.toLowerCase().endsWith(".flac"));
      if (finished) return join(staging, finished);
      const failure = await evaluate(`(() => {
        const message = document.body?.innerText ?? "";
        const match = /extractor error|please complete the captcha|could not get non-sample file|failed to fetch|uh-oh!/i.exec(message);
        return match ? message.slice(Math.max(0, match.index - 80), match.index + 800) : null;
      })()`);
      if (failure) throw new Error("Service error during download: " + failure);
    }
    throw new Error("Timed out waiting for FLAC");
  }
} finally {
  socket?.close();
  try {
    if (targetId) await send(browser, "Target.closeTarget", { targetId });
    if (browserContextId) await send(browser, "Target.disposeBrowserContext", { browserContextId });
  } finally {
    browser.close();
    try {
      execFileSync("python3", [fileURLToPath(new URL("./hires_journal.py", import.meta.url)), output],
        { stdio: "pipe" });
    } catch (error) {
      console.error("Hi-Res journal update failed: " + error.message);
    }
  }
}

function normalize(value) {
  return String(value ?? "").normalize("NFKC").toLowerCase().replace(/[^\p{L}\p{N}]+/gu, " ").trim();
}

function probe(path) {
  const { streams, format } = JSON.parse(execFileSync("ffprobe",
    ["-v", "error", "-show_streams", "-show_format", "-of", "json", path],
    { encoding: "utf8" }));
  const audio = streams.find(stream => stream.codec_type === "audio");
  if (audio?.codec_name !== "flac") return null;
  const tags = Object.fromEntries(Object.entries(format.tags ?? {}).map(([key, value]) => [key.toLowerCase(), value]));
  return {
    bits: Number(audio.bits_per_raw_sample),
    rate: Number(audio.sample_rate),
    title: normalize(tags.title),
    artist: normalize(tags.artist),
    album: normalize(tags.album),
    isrc: tags.isrc?.trim().toUpperCase(),
    releaseType: normalize(tags.releasetype),
    cover: streams.some(stream => stream.disposition?.attached_pic === 1),
    lyrics: Boolean(tags.lyrics?.trim()),
  };
}
