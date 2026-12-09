import { loadPerformances } from "./csv.js";
import { PERCORSI, UI_COPY, findPercorso } from "./percorsi.js";
import { renderLandingView } from "./views/landing.js";
import { renderEpisodeModal, renderPercorsoView } from "./views/percorso.js";

const appEl = document.getElementById("app");
const modalRoot = document.getElementById("modal-root");

const state = {
  lang: "it",
  performances: [],
  loading: true,
  error: null,
  activeTab: "iconography",
  criticalExpanded: false,
  toolkitNoticeShown: false,
  modalEpisodeId: null,
};

function parseRoute() {
  const hash = window.location.hash.replace(/^#/, "") || "/";
  const match = hash.match(/^\/percorso\/([^/?#]+)$/);
  if (match) {
    return { view: "percorso", slug: decodeURIComponent(match[1]) };
  }
  return { view: "landing", slug: null };
}

function getEpisodesForPercorso(slug) {
  return state.performances.filter((row) => row.category === slug);
}

function getNavigableEpisodes(slug) {
  const all = getEpisodesForPercorso(slug);
  if (state.activeTab === "iconography") {
    return all.filter((ep) => Boolean(ep.image_path));
  }
  return all;
}

function renderModal() {
  const route = parseRoute();
  if (route.view !== "percorso" || !state.modalEpisodeId) {
    modalRoot.innerHTML = "";
    document.body.classList.remove("modal-open");
    return;
  }

  const list = getNavigableEpisodes(route.slug);
  let idx = list.findIndex((ep) => ep.id === state.modalEpisodeId);
  let activeList = list;

  if (idx === -1) {
    activeList = getEpisodesForPercorso(route.slug);
    idx = activeList.findIndex((ep) => ep.id === state.modalEpisodeId);
  }

  if (idx === -1) {
    state.modalEpisodeId = null;
    modalRoot.innerHTML = "";
    document.body.classList.remove("modal-open");
    return;
  }

  document.body.classList.add("modal-open");
  modalRoot.innerHTML = renderEpisodeModal({
    episode: activeList[idx],
    index: idx,
    total: activeList.length,
    lang: state.lang,
  });
}

let revealObserver = null;

function initScrollReveal() {
  if (revealObserver) {
    revealObserver.disconnect();
    revealObserver = null;
  }

  const targets = appEl.querySelectorAll("[data-reveal]");
  if (!targets.length) return;

  const prefersReduced =
    window.matchMedia &&
    window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  if (prefersReduced || typeof IntersectionObserver === "undefined") {
    targets.forEach((el) => el.classList.add("is-visible"));
    return;
  }

  revealObserver = new IntersectionObserver(
    (entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          entry.target.classList.add("is-visible");
          revealObserver?.unobserve(entry.target);
        }
      });
    },
    { threshold: 0.08, rootMargin: "0px 0px -40px 0px" }
  );

  targets.forEach((el) => {
    const rect = el.getBoundingClientRect();
    if (rect.top < window.innerHeight * 0.92) {
      el.classList.add("is-visible");
    } else {
      revealObserver.observe(el);
    }
  });
}

function render() {
  const route = parseRoute();

  if (route.view === "landing") {
    const copy = UI_COPY[state.lang];
    document.title = `Scuola del Dissenso — ${copy.landingTagline}`;
    state.modalEpisodeId = null;
    appEl.innerHTML = renderLandingView({
      percorsi: PERCORSI,
      performances: state.performances,
      lang: state.lang,
    });
    renderModal();
    initScrollReveal();
    return;
  }

  const percorso = findPercorso(route.slug);
  if (!percorso) {
    const copy = UI_COPY[state.lang];
    document.title = "PERCORSI — Scuola del Dissenso";
    appEl.innerHTML = `
      <main class="landing-main">
        <p class="status-message">${copy.notFound}</p>
        <p class="status-message"><a href="#/" class="back-link">← ${copy.backToPercorsi}</a></p>
      </main>
    `;
    renderModal();
    return;
  }

  document.title = `${percorso.name} — Scuola del Dissenso`;
  const episodes = getEpisodesForPercorso(percorso.slug);

  appEl.innerHTML = renderPercorsoView({
    percorso,
    episodes,
    lang: state.lang,
    activeTab: state.activeTab,
    criticalExpanded: state.criticalExpanded,
    toolkitNoticeShown: state.toolkitNoticeShown,
    loading: state.loading,
    error: state.error,
  });

  renderModal();
}

function stepModal(delta) {
  const route = parseRoute();
  if (route.view !== "percorso" || !state.modalEpisodeId) return;
  const list = getNavigableEpisodes(route.slug);
  const idx = list.findIndex((ep) => ep.id === state.modalEpisodeId);
  if (idx === -1 || list.length <= 1) return;
  const nextIdx = (idx + delta + list.length) % list.length;
  state.modalEpisodeId = list[nextIdx].id;
  renderModal();
}

/* Global Event Delegation */
appEl.addEventListener("click", (event) => {
  const scrollBtn = event.target.closest("[data-scroll-to]");
  if (scrollBtn) {
    const target = document.getElementById(scrollBtn.dataset.scrollTo);
    if (target) {
      target.scrollIntoView({ behavior: "smooth", block: "start" });
    }
    return;
  }

  const langBtn = event.target.closest("[data-lang]");
  if (langBtn) {
    const nextLang = langBtn.dataset.lang;
    if (nextLang !== state.lang) {
      state.lang = nextLang;
      document.documentElement.lang = nextLang;
      render();
    }
    return;
  }

  const tabBtn = event.target.closest("[data-tab]");
  if (tabBtn) {
    state.activeTab = tabBtn.dataset.tab;
    render();
    return;
  }

  const actionBtn = event.target.closest("[data-action]");
  if (actionBtn) {
    const action = actionBtn.dataset.action;
    if (action === "toggle-critical") {
      state.criticalExpanded = !state.criticalExpanded;
      render();
    } else if (action === "toolkit") {
      state.toolkitNoticeShown = true;
      render();
    }
    return;
  }

  const episodeTrigger = event.target.closest("[data-episode-id]");
  if (episodeTrigger) {
    state.modalEpisodeId = episodeTrigger.dataset.episodeId;
    renderModal();
  }
});

modalRoot.addEventListener("click", (event) => {
  if (event.target.hasAttribute("data-modal-backdrop")) {
    state.modalEpisodeId = null;
    renderModal();
    return;
  }

  const actionBtn = event.target.closest("[data-modal-action]");
  if (!actionBtn) return;

  const action = actionBtn.dataset.modalAction;
  if (action === "close") {
    state.modalEpisodeId = null;
    renderModal();
  } else if (action === "prev") {
    stepModal(-1);
  } else if (action === "next") {
    stepModal(1);
  }
});

window.addEventListener("keydown", (event) => {
  if (!state.modalEpisodeId) return;
  if (event.key === "Escape") {
    state.modalEpisodeId = null;
    renderModal();
  } else if (event.key === "ArrowLeft") {
    stepModal(-1);
  } else if (event.key === "ArrowRight") {
    stepModal(1);
  }
});

window.addEventListener("hashchange", () => {
  state.activeTab = "iconography";
  state.criticalExpanded = false;
  state.toolkitNoticeShown = false;
  state.modalEpisodeId = null;
  window.scrollTo({ top: 0, behavior: "instant" });
  render();
});

async function init() {
  render();
  try {
    state.performances = await loadPerformances();
    state.loading = false;
  } catch (err) {
    state.loading = false;
    state.error = err instanceof Error ? err.message : String(err);
  }
  render();
}

init();
