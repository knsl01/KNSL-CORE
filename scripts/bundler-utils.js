/**
 * Shared utilities for the KNSL bundler runtime.
 *
 * These functions are extracted from duplicated patterns in index.html's
 * inline bundler script. They are defined on `window.__bundler` so that
 * both the parent frame and same-origin srcdoc iframes can access them.
 *
 * Usage (inline in index.html):
 *   window.__bundler = { safeDecode, parseRouteHash, scrollToTarget, ... };
 *
 * From iframe click interceptor:
 *   parent.__bundler.safeDecode(s)
 *   parent.__bundler.parseRouteHash(hash)
 */

// --- URI Decoding -----------------------------------------------------------

/**
 * Safely decode a URI component, returning the original string on failure.
 * Prevents URIError from malformed percent-encoded sequences.
 *
 * @param {string} s - The string to decode
 * @returns {string} Decoded string, or original if decoding fails
 */
function safeDecode(s) {
  try { return decodeURIComponent(s); } catch (e) { return s; }
}

// --- Route Parsing ----------------------------------------------------------

/**
 * Parse a hash string in the format `#/pageId` or `#/pageId:anchor`.
 * Returns the page ID and optional anchor fragment.
 *
 * @param {string} hash - The location.hash value (e.g. "#/page:section")
 * @param {string} fallbackId - Default page ID when hash doesn't match
 * @returns {{ id: string, anchor: string }}
 */
function parseRouteHash(hash, fallbackId) {
  if (!hash || hash.slice(0, 2) !== '#/') return { id: fallbackId, anchor: '' };
  var h = hash.slice(2);
  var i = h.indexOf(':');
  return i < 0
    ? { id: safeDecode(h), anchor: '' }
    : { id: safeDecode(h.slice(0, i)), anchor: safeDecode(h.slice(i + 1)) };
}

// --- Scrolling --------------------------------------------------------------

/**
 * Scroll to an element by ID within a window context, or scroll to top.
 * Consolidates the repeated scroll-to-element-or-top pattern.
 *
 * @param {Window} win - The window/contentWindow to scroll within
 * @param {string} elementId - Element ID to scroll to (falsy = scroll to top)
 * @param {boolean} smooth - Whether to use smooth scrolling
 */
function scrollToTarget(win, elementId, smooth) {
  var el = elementId && win.document.getElementById(elementId);
  var behavior = smooth ? 'smooth' : 'auto';
  if (el) {
    el.scrollIntoView(smooth ? { behavior: behavior } : undefined);
  } else {
    win.scrollTo(smooth ? { top: 0, behavior: behavior } : 0, 0);
  }
}

// --- Asset Decoding ---------------------------------------------------------

/**
 * Decode a base64 string into a Uint8Array.
 *
 * @param {string} data - Base64-encoded string
 * @returns {Uint8Array}
 */
function base64ToBytes(data) {
  var binaryStr = atob(data);
  var bytes = new Uint8Array(binaryStr.length);
  for (var i = 0; i < binaryStr.length; i++) bytes[i] = binaryStr.charCodeAt(i);
  return bytes;
}

/**
 * Decompress gzip-compressed bytes using the DecompressionStream API.
 * Returns the original bytes if DecompressionStream is unavailable.
 *
 * @param {Uint8Array} bytes - Gzip-compressed data
 * @returns {Promise<Uint8Array>} Decompressed data
 */
async function decompressGzip(bytes) {
  if (typeof DecompressionStream === 'undefined') {
    console.warn('DecompressionStream not available, returning raw bytes');
    return bytes;
  }
  var ds = new DecompressionStream('gzip');
  var writer = ds.writable.getWriter();
  var reader = ds.readable.getReader();
  writer.write(bytes);
  writer.close();
  var chunks = [];
  var totalLen = 0;
  while (true) {
    var result = await reader.read();
    if (result.done) break;
    chunks.push(result.value);
    totalLen += result.value.length;
  }
  var finalBytes = new Uint8Array(totalLen);
  var offset = 0;
  for (var k = 0; k < chunks.length; k++) {
    finalBytes.set(chunks[k], offset);
    offset += chunks[k].length;
  }
  return finalBytes;
}

/**
 * Decode a manifest asset entry (base64 + optional gzip) into a blob URL.
 *
 * @param {{ data: string, mime: string, compressed?: boolean }} entry
 * @returns {Promise<string>} Blob URL for the decoded asset
 */
async function decodeAssetToBlob(entry) {
  var bytes = base64ToBytes(entry.data);
  var finalBytes = entry.compressed ? await decompressGzip(bytes) : bytes;
  return URL.createObjectURL(new Blob([finalBytes], { type: entry.mime }));
}

// --- HTML Manipulation ------------------------------------------------------

/**
 * Inject a script string after the <head> opening tag in an HTML string.
 * Preserves DOCTYPE positioning to avoid quirks mode.
 *
 * @param {string} html - The HTML string to modify
 * @param {string} scriptContent - JavaScript source to inject
 * @returns {string} Modified HTML with injected script
 */
function injectHeadScript(html, scriptContent) {
  var escaped = scriptContent.split('</' + 'script').join('<\\/' + 'script');
  var tag = '<script>' + escaped + '</' + 'script>';
  var headOpen = html.match(/<head[^>]*>/i);
  if (headOpen) {
    var hi = headOpen.index + headOpen[0].length;
    return html.slice(0, hi) + tag + html.slice(hi);
  }
  return html;
}

// --- DOM Cleanup ------------------------------------------------------------

/**
 * Remove bundler splash/placeholder and loading indicator elements.
 *
 * @param {Element|null} loadingEl - The loading indicator element
 */
function removeSplash(loadingEl) {
  var splash = document.getElementById('__bundler_thumbnail') ||
               document.getElementById('__bundler_placeholder');
  if (splash) splash.remove();
  if (loadingEl) loadingEl.remove();
}

// --- Anchor Detection -------------------------------------------------------

/**
 * Build the click interceptor script body for multi-page bundles.
 * This is injected into each iframe page to handle navigation.
 * Uses parent.__bundler utilities to avoid duplicating logic.
 *
 * @param {string} pageIdsJson - JSON-serialized array of page IDs
 * @returns {string} JavaScript source for the click handler
 */
function buildClickInterceptor(pageIdsJson) {
  return 'window.__bundler_pages = ' + pageIdsJson + ';' +
    'document.addEventListener("click", function(e){' +
      'if (e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey || e.defaultPrevented) return;' +
      'var a = null, p = e.composedPath ? e.composedPath() : [e.target];' +
      'for (var j = 0; j < p.length && !a; j++) {' +
        'var n = p[j], tn = n && n.tagName;' +
        'if (tn === "A" || tn === "a" || tn === "AREA") a = n;' +
      '}' +
      'if (!a && e.target.closest) a = e.target.closest("a, area");' +
      'if (!a || a.hasAttribute("download")) return;' +
      'var tg = a.getAttribute("target");' +
      'if (tg && tg !== "_self") return;' +
      'var h = a.getAttribute("href") || a.getAttribute("xlink:href");' +
      'if (!h || /^javascript:/i.test(h)) return;' +
      'if (h.charAt(0) !== "#") {' +
        'if (!tg) { var b = document.querySelector("base[target]"); if (b && b.getAttribute("target") !== "_self") return; }' +
        'e.preventDefault();' +
        'if (/^(?:[a-z][a-z0-9+.-]*:|\\/\\/)/i.test(h)) parent.location.assign(h);' +
        'return;' +
      '}' +
      'e.preventDefault();' +
      'if (h.slice(0, 2) === "#/") {' +
        'var r = parent.__bundler.parseRouteHash(h, "");' +
        'if (window.__bundler_pages.indexOf(r.id) >= 0) { parent.location.hash = h; return; }' +
      '}' +
      'var el = h.length > 1 ? document.getElementById(h.slice(1)) : null;' +
      'if (el) el.scrollIntoView({behavior:"smooth"});' +
      'else scrollTo({top:0, behavior:"smooth"});' +
    '});';
}

// --- Exports ----------------------------------------------------------------

if (typeof module !== 'undefined' && module.exports) {
  module.exports = {
    safeDecode,
    parseRouteHash,
    scrollToTarget,
    base64ToBytes,
    decompressGzip,
    decodeAssetToBlob,
    injectHeadScript,
    removeSplash,
    buildClickInterceptor,
  };
}
