// HTML kaçışı (EKO-CKR-4a: extension.js'ten ayrıldı).
"use strict";

/**
 * HTML kaçışı: & < > " karakterleri varlığa çevrilir.
 * @param {unknown} t
 * @returns {string}
 */
function kacis(t) {
  return String(t == null ? "" : t).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
}

module.exports = { kacis };
