import { useEffect, useRef } from 'react';
import { LanguageCode } from '../lib/i18n';

const API_BASE = (import.meta.env.VITE_API_BASE_URL || '/api').replace(/\/$/, '');

const SKIP_TAGS = new Set(['SCRIPT', 'STYLE', 'NOSCRIPT', 'CODE', 'PRE', 'SVG', 'TEXTAREA', 'INPUT']);
const SKIP_EXACT = new Set([
  'YieldVision',
  'YieldAI',
  'Ctrl+K',
  'T/Ha',
  'Q/Acre',
  'Q/A',
  'KK',
  'ONI',
  'NPK',
  'PDF',
  'CSV',
  'MAE',
  'MSE',
  'RMSE',
  'R²',
  'SVR',
  'OLS',
  'ID',
]);

// Regional Indian Unicode blocks (Devanagari, Bengali/Assamese, Gurmukhi, Gujarati, Oriya, Tamil, Telugu, Kannada, Malayalam)
const NON_LATIN_INDIC_RE = /[\u0900-\u0D7F]/;
const HAS_ASCII_WORDS_RE = /[A-Za-z]{2,}/;

const originalTextMap = new WeakMap<Text, string>();
const appliedTextMap = new WeakMap<Text, string>();
const originalPlaceholderMap = new WeakMap<Element, string>();
const appliedPlaceholderMap = new WeakMap<Element, string>();

const memoryCache: Record<string, Record<string, string>> = {};

function loadLangCache(lang: string): Record<string, string> {
  if (memoryCache[lang]) return memoryCache[lang];
  try {
    const raw = localStorage.getItem(`yieldvision_tr_v1_${lang}`);
    if (raw) {
      memoryCache[lang] = JSON.parse(raw);
      return memoryCache[lang];
    }
  } catch {
    // ignore storage errors
  }
  memoryCache[lang] = {};
  return memoryCache[lang];
}

function saveLangCache(lang: string, cache: Record<string, string>) {
  try {
    localStorage.setItem(`yieldvision_tr_v1_${lang}`, JSON.stringify(cache));
  } catch {
    // ignore quota errors
  }
}

function shouldSkipElement(el: Element | null): boolean {
  let curr: Element | null = el;
  while (curr) {
    if (SKIP_TAGS.has(curr.tagName)) return true;
    if (curr.getAttribute('data-no-translate') === 'true') return true;
    curr = curr.parentElement;
  }
  return false;
}

function isTranslatableText(raw: string): boolean {
  const trimmed = raw.trim();
  if (!trimmed || trimmed.length > 480) return false;
  if (SKIP_EXACT.has(trimmed)) return false;
  if (NON_LATIN_INDIC_RE.test(trimmed)) return false;
  if (!HAS_ASCII_WORDS_RE.test(trimmed)) return false;
  return true;
}

export function useAutoTranslate(language: LanguageCode) {
  const isApplyingRef = useRef(false);
  const debounceTimerRef = useRef<number | null>(null);
  const activeLangRef = useRef<LanguageCode>(language);

  useEffect(() => {
    activeLangRef.current = language;
    let cancelled = false;

    const runTranslationPass = async () => {
      if (cancelled || !document.body) return;
      const targetLang = activeLangRef.current;

      const textNodes: Text[] = [];
      const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
      let node: Node | null;
      while ((node = walker.nextNode())) {
        const textNode = node as Text;
        if (shouldSkipElement(textNode.parentElement)) continue;
        const currentVal = textNode.nodeValue || '';
        const appliedVal = appliedTextMap.get(textNode);

        // If React rendered fresh content or this node hasn't been recorded yet, record its source
        if (appliedVal === undefined || currentVal !== appliedVal) {
          originalTextMap.set(textNode, currentVal);
        }
        textNodes.push(textNode);
      }

      const placeholderEls = Array.from(document.querySelectorAll('input[placeholder], textarea[placeholder]'));
      for (const el of placeholderEls) {
        if (shouldSkipElement(el.parentElement)) continue;
        const currPh = el.getAttribute('placeholder') || '';
        const appliedPh = appliedPlaceholderMap.get(el);
        if (appliedPh === undefined || currPh !== appliedPh) {
          originalPlaceholderMap.set(el, currPh);
        }
      }

      // Restore English originals when language is 'en'
      if (targetLang === 'en') {
        isApplyingRef.current = true;
        try {
          for (const textNode of textNodes) {
            const orig = originalTextMap.get(textNode);
            if (orig !== undefined && textNode.nodeValue !== orig) {
              textNode.nodeValue = orig;
            }
            appliedTextMap.delete(textNode);
          }
          for (const el of placeholderEls) {
            const origPh = originalPlaceholderMap.get(el);
            if (origPh !== undefined && el.getAttribute('placeholder') !== origPh) {
              el.setAttribute('placeholder', origPh);
            }
            appliedPlaceholderMap.delete(el);
          }
        } finally {
          isApplyingRef.current = false;
        }
        return;
      }

      const cache = loadLangCache(targetLang);
      const pendingMap = new Map<string, Array<{ type: 'text'; node: Text; orig: string } | { type: 'ph'; el: Element; orig: string }>>();

      for (const textNode of textNodes) {
        const orig = originalTextMap.get(textNode) ?? textNode.nodeValue ?? '';
        if (!isTranslatableText(orig)) continue;
        const key = orig.trim();
        const list = pendingMap.get(key) || [];
        list.push({ type: 'text', node: textNode, orig });
        pendingMap.set(key, list);
      }

      for (const el of placeholderEls) {
        const orig = originalPlaceholderMap.get(el) ?? el.getAttribute('placeholder') ?? '';
        if (!isTranslatableText(orig)) continue;
        const key = orig.trim();
        const list = pendingMap.get(key) || [];
        list.push({ type: 'ph', el, orig });
        pendingMap.set(key, list);
      }

      const applyKey = (key: string, translated: string) => {
        const targets = pendingMap.get(key);
        if (!targets) return;
        for (const item of targets) {
          if (item.type === 'text') {
            const leading = item.orig.match(/^\s*/)?.[0] || '';
            const trailing = item.orig.match(/\s*$/)?.[0] || '';
            const nextVal = `${leading}${translated}${trailing}`;
            if (item.node.nodeValue !== nextVal) {
              item.node.nodeValue = nextVal;
            }
            appliedTextMap.set(item.node, nextVal);
          } else {
            if (item.el.getAttribute('placeholder') !== translated) {
              item.el.setAttribute('placeholder', translated);
            }
            appliedPlaceholderMap.set(item.el, translated);
          }
        }
      };

      const missingKeys: string[] = [];
      isApplyingRef.current = true;
      try {
        for (const key of pendingMap.keys()) {
          if (cache[key]) {
            applyKey(key, cache[key]);
          } else {
            missingKeys.push(key);
          }
        }
      } finally {
        isApplyingRef.current = false;
      }

      // Fetch missing translations in batches of 60
      for (let i = 0; i < missingKeys.length; i += 60) {
        if (cancelled || activeLangRef.current !== targetLang) return;
        const chunk = missingKeys.slice(i, i + 60);
        try {
          const res = await fetch(`${API_BASE}/translate`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ target_lang: targetLang, texts: chunk }),
          });
          if (!res.ok) continue;
          const data = await res.json();
          const trMap: Record<string, string> = data?.translations || {};
          if (cancelled || activeLangRef.current !== targetLang) return;

          isApplyingRef.current = true;
          try {
            for (const [src, dst] of Object.entries(trMap)) {
              if (dst) {
                cache[src] = dst;
                applyKey(src, dst);
              }
            }
            saveLangCache(targetLang, cache);
          } finally {
            isApplyingRef.current = false;
          }
        } catch {
          // keep original text on network error
        }
      }
    };

    const schedulePass = () => {
      if (debounceTimerRef.current) {
        window.clearTimeout(debounceTimerRef.current);
      }
      debounceTimerRef.current = window.setTimeout(() => {
        runTranslationPass();
      }, 120);
    };

    // Run immediately on language change
    runTranslationPass();

    // Observe dynamic page/modal/API updates
    const observer = new MutationObserver(() => {
      if (isApplyingRef.current) return;
      if (activeLangRef.current === 'en') return;
      schedulePass();
    });

    observer.observe(document.body, {
      childList: true,
      subtree: true,
      characterData: true,
    });

    return () => {
      cancelled = true;
      observer.disconnect();
      if (debounceTimerRef.current) {
        window.clearTimeout(debounceTimerRef.current);
      }
    };
  }, [language]);
}
