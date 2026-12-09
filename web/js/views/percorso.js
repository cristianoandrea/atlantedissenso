import { parseReferenceEntries } from "../csv.js";
import { UI_COPY } from "../percorsi.js";
import { renderLangSwitch } from "./landing.js";

function escapeHtml(str) {
  return String(str ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function getEpisodeTitle(ep) {
  if (ep.event) return ep.event;
  if (ep.context) {
    const snippet = ep.context.split(/[.\n]/)[0].trim();
    return snippet.length > 72 ? snippet.slice(0, 72) + "…" : snippet;
  }
  return ep.id;
}

function renderSectionHeader(label) {
  return `
    <div class="slide-section__header">
      <div class="slide-section__rule" aria-hidden="true"></div>
      <h2 class="slide-section__label">${escapeHtml(label)}</h2>
    </div>
  `;
}

/**
 * Renders the detailed breakdown of a single artistic percorso,
 * structured directly after the black-background presentation slides.
 */
export function renderPercorsoView({
  percorso,
  episodes,
  lang,
  activeTab,
  criticalExpanded,
  toolkitNoticeShown,
  loading,
  error,
}) {
  const copy = UI_COPY[lang];
  const withImages = episodes.filter((ep) => Boolean(ep.image_path));
  const isUpcoming = percorso.status === "upcoming" && episodes.length === 0;

  const metaParts = [escapeHtml(percorso.nucleo[lang])];
  if (episodes.length > 0) {
    metaParts.push(escapeHtml(copy.episodesCount(episodes.length)));
    metaParts.push(escapeHtml(copy.imagesCount(withImages.length)));
  } else if (isUpcoming) {
    metaParts.push(escapeHtml(copy.upcomingBadge));
  }

  const bodyHtml = isUpcoming
    ? renderUpcomingBody(percorso, copy, lang)
    : renderActiveBody({
        percorso,
        episodes,
        withImages,
        lang,
        copy,
        activeTab,
        criticalExpanded,
        toolkitNoticeShown,
        loading,
        error,
      });

  return `
    <header class="topbar">
      <div class="topbar__left">
        <a href="#/" class="back-link">
          <span class="back-link__arrow" aria-hidden="true">←</span>
          <span>${escapeHtml(copy.backToPercorsi)}</span>
        </a>
      </div>
      <div class="topbar__center"></div>
      <div class="topbar__right">
        ${renderLangSwitch(lang)}
      </div>
    </header>

    <main class="detail-main">
      <section class="detail-hero">
        <h1 class="detail-hero__heading">${escapeHtml(percorso.code)} ${escapeHtml(percorso.slideTitle)}</h1>
        <p class="detail-hero__subtitle">${escapeHtml(percorso.subtitle)}</p>
        <div class="detail-hero__meta">
          ${metaParts.join('<span class="detail-hero__meta-sep" aria-hidden="true">/</span>')}
        </div>
      </section>

      ${bodyHtml}
    </main>
  `;
}

function renderUpcomingBody(percorso, copy, lang) {
  return `
    <section class="slide-section">
      ${renderSectionHeader(copy.upcomingNoticeTitle)}
      <div class="upcoming-panel">
        <img
          class="upcoming-panel__cover"
          src="${escapeHtml(percorso.coverImage)}"
          alt="${escapeHtml(percorso.coverAlt)}"
        />
        <div class="upcoming-panel__body">
          <span class="upcoming-panel__badge">${escapeHtml(percorso.index)} — ${escapeHtml(percorso.nucleo[lang])}</span>
          <p class="upcoming-panel__text">${escapeHtml(percorso.overview?.[lang] || "")}</p>
          <p class="upcoming-panel__text">${escapeHtml(copy.upcomingNoticeBody)}</p>
        </div>
      </div>
    </section>
  `;
}

function renderActiveBody({
  percorso,
  episodes,
  withImages,
  lang,
  copy,
  activeTab,
  criticalExpanded,
  toolkitNoticeShown,
  loading,
  error,
}) {
  const criticalHtml = percorso.criticalText
    ? `
      <section class="slide-section">
        ${renderSectionHeader(copy.sectionCriticalText)}
        <div class="critical-text">
          <p class="critical-text__citation">
            <span class="critical-text__author">${escapeHtml(percorso.criticalText.author)}</span>,
            <span class="critical-text__work">${escapeHtml(percorso.criticalText.work)}</span>
            <span class="critical-text__journal">${escapeHtml(percorso.criticalText.publication)}</span>
          </p>
          <p class="critical-text__excerpt">
            ${escapeHtml(
              criticalExpanded
                ? percorso.criticalText.excerptFull
                : percorso.criticalText.excerptShort
            )}
          </p>
          <button type="button" class="critical-text__more" data-action="toggle-critical">
            ${escapeHtml(criticalExpanded ? copy.readLess : copy.readMore)}
          </button>
        </div>
      </section>
    `
    : "";

  let iconographyContent = "";
  if (loading) {
    iconographyContent = `<div class="status-message">${escapeHtml(copy.loading)}</div>`;
  } else if (error) {
    iconographyContent = `<div class="status-message">${escapeHtml(copy.errorPrefix)}: ${escapeHtml(error)}</div>`;
  } else if (activeTab === "index") {
    const rows = episodes
      .map((ep, idx) => {
        const num = String(idx + 1).padStart(2, "0");
        return `
          <button
            type="button"
            class="episode-row episode-row--clickable"
            data-episode-id="${escapeHtml(ep.id)}"
          >
            <span class="episode-row__num">${num}</span>
            <span class="episode-row__date">${escapeHtml(ep.date || ep.year || "—")}</span>
            <span class="episode-row__title">${escapeHtml(getEpisodeTitle(ep))}</span>
            <span class="episode-row__place">${escapeHtml(ep.location || copy.noPlace)}</span>
            <span class="episode-row__arrow" aria-hidden="true">→</span>
          </button>
        `;
      })
      .join("");

    iconographyContent = `
      <div class="episode-index" role="list">
        <div class="episode-row episode-row--header" aria-hidden="true">
          <span>#</span>
          <span>${escapeHtml(copy.colDate)}</span>
          <span>${escapeHtml(copy.colEvent)}</span>
          <span>${escapeHtml(copy.colPlace)}</span>
          <span></span>
        </div>
        ${rows}
      </div>
    `;
  } else {
    const tiles = withImages
      .map((ep) => {
        const title = getEpisodeTitle(ep);
        return `
          <button
            type="button"
            class="iconography-item"
            data-episode-id="${escapeHtml(ep.id)}"
          >
            <img
              class="iconography-item__img"
              src="${escapeHtml(ep.image_path)}"
              alt="${escapeHtml(title)}"
              loading="lazy"
              decoding="async"
            />
            <div class="iconography-item__meta">
              <span class="iconography-item__year">${escapeHtml(ep.date || ep.year || "—")}</span>
              <span class="iconography-item__title">${escapeHtml(title)}</span>
              ${
                ep.location
                  ? `<span class="iconography-item__place">${escapeHtml(ep.location)}</span>`
                  : ""
              }
            </div>
          </button>
        `;
      })
      .join("");

    iconographyContent = `<div class="iconography-grid">${tiles}</div>`;
  }

  const iconographyHtml = `
    <section class="slide-section">
      ${renderSectionHeader(copy.sectionIconography)}
      <div class="iconography-toolbar">
        <div class="view-tabs" role="tablist">
          <button
            type="button"
            role="tab"
            aria-selected="${activeTab === "iconography"}"
            class="view-tab ${activeTab === "iconography" ? "view-tab--active" : ""}"
            data-tab="iconography"
          >
            ${escapeHtml(copy.tabIconography)} (${withImages.length})
          </button>
          <button
            type="button"
            role="tab"
            aria-selected="${activeTab === "index"}"
            class="view-tab ${activeTab === "index" ? "view-tab--active" : ""}"
            data-tab="index"
          >
            ${escapeHtml(copy.tabIndex)} (${episodes.length})
          </button>
        </div>
        <span class="iconography-hint">${escapeHtml(copy.iconographyHint)}</span>
      </div>
      ${iconographyContent}
    </section>
  `;

  const program = percorso.publicProgram;
  const programParagraphs = (program?.[lang] || [])
    .map((p) => `<p>${escapeHtml(p)}</p>`)
    .join("");
  const speakersHtml =
    program?.speakers?.length > 0
      ? `
        <h3 class="program-sublabel">${escapeHtml(copy.speakersLabel)}</h3>
        <div class="speakers-list">
          ${program.speakers
            .map(
              (s) => `
                <article class="speaker-card">
                  <h4 class="speaker-card__name">${escapeHtml(s.name)}</h4>
                  <p class="speaker-card__bio">${escapeHtml(s.bio[lang])}</p>
                </article>
              `
            )
            .join("")}
        </div>
      `
      : "";

  const publicProgramHtml = program
    ? `
      <section class="slide-section">
        ${renderSectionHeader(copy.sectionPublicProgram)}
        <div class="program-copy">${programParagraphs}</div>
        ${speakersHtml}
      </section>
    `
    : "";

  const tracceHtml = `
    <section class="slide-section">
      ${renderSectionHeader(copy.sectionTracce)}
      <p class="tracce-body">${escapeHtml(copy.tracceCopy)}</p>
      <div class="toolkit-bar">
        <button type="button" class="toolkit-action" data-action="toolkit">
          ${escapeHtml(copy.downloadToolkit)} →
        </button>
        <p class="toolkit-note">
          ${escapeHtml(toolkitNoticeShown ? copy.toolkitPending : copy.toolkitNote)}
        </p>
      </div>
    </section>
  `;

  return criticalHtml + iconographyHtml + publicProgramHtml + tracceHtml;
}

/**
 * Renders the expandable episode modal showing the five fields
 * defined in the presentation slides:
 * Nome episodio, Luogo, Data, Contesto storico, Link per approfondire.
 */
export function renderEpisodeModal({ episode, index, total, lang }) {
  const copy = UI_COPY[lang];
  const title = getEpisodeTitle(episode);

  const rawSources = [
    episode.online_sources,
    episode.publications,
    episode.archives,
    episode.image_source_url,
  ].filter(Boolean);

  const linkItems = rawSources.flatMap((raw) => parseReferenceEntries(raw));
  const linksHtml =
    linkItems.length > 0
      ? `
        <div class="detail-field">
          <span class="detail-field__label">${escapeHtml(copy.fieldLinks)}</span>
          <ul class="detail-links">
            ${linkItems
              .map((item) => {
                if (item.type === "url") {
                  return `<li><a href="${escapeHtml(item.url)}" target="_blank" rel="noopener noreferrer">${escapeHtml(item.label)} ↗</a></li>`;
                }
                return `<li class="detail-links__text">${escapeHtml(item.text)}</li>`;
              })
              .join("")}
          </ul>
        </div>
      `
      : "";

  const mediaHtml = episode.image_path
    ? `
      <div class="modal-sheet__media">
        <img
          class="modal-sheet__img"
          src="${escapeHtml(episode.image_path)}"
          alt="${escapeHtml(title)}"
        />
        ${
          episode.image_caption && episode.image_caption.toLowerCase() !== "missing"
            ? `<p class="modal-sheet__caption">${escapeHtml(episode.image_caption)}</p>`
            : ""
        }
      </div>
    `
    : "";

  return `
    <div class="modal-backdrop" data-modal-backdrop role="dialog" aria-modal="true" aria-label="${escapeHtml(title)}">
      <div class="modal-sheet">
        <div class="modal-sheet__top">
          <span class="modal-sheet__counter">
            ${String(index + 1).padStart(2, "0")} / ${String(total).padStart(2, "0")}
          </span>
          <div class="modal-sheet__controls">
            ${
              total > 1
                ? `
                  <button type="button" class="modal-btn" data-modal-action="prev">${escapeHtml(copy.modalPrev)}</button>
                  <button type="button" class="modal-btn" data-modal-action="next">${escapeHtml(copy.modalNext)}</button>
                `
                : ""
            }
            <button type="button" class="modal-btn modal-btn--close" data-modal-action="close">
              ${escapeHtml(copy.modalClose)}
            </button>
          </div>
        </div>

        <div class="modal-sheet__body ${episode.image_path ? "" : "modal-sheet__body--no-image"}">
          ${mediaHtml}
          <div class="modal-sheet__details">
            <div class="detail-field">
              <span class="detail-field__label">${escapeHtml(copy.fieldEvent)}</span>
              <h2 class="detail-field__title">${escapeHtml(title)}</h2>
            </div>

            <div class="detail-meta-pair">
              <div class="detail-field">
                <span class="detail-field__label">${escapeHtml(copy.fieldPlace)}</span>
                <p class="detail-field__value">${escapeHtml(episode.location || copy.noPlace)}</p>
              </div>
              <div class="detail-field">
                <span class="detail-field__label">${escapeHtml(copy.fieldDate)}</span>
                <p class="detail-field__value">${escapeHtml(episode.date || episode.year || copy.noPlace)}</p>
              </div>
            </div>

            ${
              episode.subcategory
                ? `
                  <div class="detail-field">
                    <span class="detail-field__label">${escapeHtml(copy.fieldSubcat)}</span>
                    <p class="detail-field__value">${escapeHtml(episode.subcategory)}</p>
                  </div>
                `
                : ""
            }

            <div class="detail-field">
              <span class="detail-field__label">${escapeHtml(copy.fieldContext)}</span>
              <p class="detail-field__value">${escapeHtml(episode.context || copy.noContext)}</p>
            </div>

            ${linksHtml}
          </div>
        </div>
      </div>
    </div>
  `;
}
