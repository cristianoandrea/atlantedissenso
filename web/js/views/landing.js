import { TEAM_MEMBERS, UI_COPY } from "../percorsi.js";

function escapeHtml(str) {
  return String(str ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

export function renderLangSwitch(lang) {
  return `
    <div class="lang-switch" role="group" aria-label="Language">
      <button
        type="button"
        class="lang-switch__btn ${lang === "it" ? "lang-switch__btn--active" : ""}"
        data-lang="it"
        aria-pressed="${lang === "it"}"
      >ITA</button>
      <span class="lang-switch__sep" aria-hidden="true">/</span>
      <button
        type="button"
        class="lang-switch__btn ${lang === "en" ? "lang-switch__btn--active" : ""}"
        data-lang="en"
        aria-pressed="${lang === "en"}"
      >ENG</button>
    </div>
  `;
}

/**
 * Renders the Net Art Anthology-inspired landing page:
 * 1. Full-viewport monumental title + short tagline + scroll cue
 * 2. Editorial project explanation revealed on scroll
 * 3. Curated Percorsi grid to choose where to go next
 */
export function renderLandingView({ percorsi, performances = [], lang }) {
  const copy = UI_COPY[lang];

  const episodeCounts = performances.reduce((acc, row) => {
    acc[row.category] = (acc[row.category] || 0) + 1;
    return acc;
  }, {});

  const introParagraphsHtml = copy.introParagraphs
    .map(
      (paragraph, idx) =>
        `<p class="landing-intro__p ${idx === 0 ? "landing-intro__p--lead" : ""}">${paragraph}</p>`
    )
    .join("");

  const cardsHtml = percorsi
    .map((p) => {
      const isUpcoming = p.status === "upcoming";
      const count = episodeCounts[p.slug] || 0;
      const metaLabel = isUpcoming
        ? copy.upcomingBadge
        : count > 0
          ? copy.cardEpisodesShort(count)
          : "";

      return `
        <a
          href="#/percorso/${encodeURIComponent(p.slug)}"
          class="percorso-card ${isUpcoming ? "percorso-card--upcoming" : ""}"
          aria-label="${escapeHtml(p.name)} — ${escapeHtml(p.nucleo[lang])}"
        >
          <div class="percorso-card__media">
            <img
              class="percorso-card__img"
              src="${escapeHtml(p.coverImage)}"
              alt="${escapeHtml(p.coverAlt)}"
              loading="lazy"
              decoding="async"
            />
          </div>
          <div class="percorso-card__scrim" aria-hidden="true"></div>
          <div class="percorso-card__content">
            <div class="percorso-card__top-meta">
              <span class="percorso-card__index">${escapeHtml(p.index)}</span>
              ${
                metaLabel
                  ? `<span class="percorso-card__status ${isUpcoming ? "" : "percorso-card__status--active"}">${escapeHtml(metaLabel)}</span>`
                  : ""
              }
            </div>
            <h3 class="percorso-card__name">${escapeHtml(p.name)}</h3>
            <span class="percorso-card__nucleo">${escapeHtml(p.nucleo[lang])}</span>
          </div>
        </a>
      `;
    })
    .join("");

  return `
    <header class="topbar topbar--landing">
      <div class="topbar__left">
        <nav class="landing-nav" aria-label="Navigazione">
          <button type="button" class="landing-nav__link" data-scroll-to="landing-intro">
            ${escapeHtml(copy.navIntro)}
          </button>
          <span class="landing-nav__sep" aria-hidden="true">/</span>
          <button type="button" class="landing-nav__link" data-scroll-to="landing-percorsi">
            ${escapeHtml(copy.navPercorsi)}
          </button>
          <span class="landing-nav__sep" aria-hidden="true">/</span>
          <button type="button" class="landing-nav__link" data-scroll-to="landing-about">
            ${escapeHtml(copy.navAbout)}
          </button>
        </nav>
      </div>
      <div class="topbar__center"></div>
      <div class="topbar__right">
        ${renderLangSwitch(lang)}
      </div>
    </header>

    <main class="landing-flow">
      <section class="landing-hero" id="landing-hero" aria-labelledby="landing-hero-title">
        <div class="landing-hero__inner">
          <h1 id="landing-hero-title" class="landing-hero__title">
            <span>SCUOLA</span>
            <span>DEL DISSENSO</span>
          </h1>
          <p class="landing-hero__tagline">${escapeHtml(copy.landingTagline)}</p>
        </div>

        <div class="landing-hero__bottom">
          <div class="landing-hero__coords">
            <span>${escapeHtml(copy.heroMetaScope)}</span>
            <span class="landing-hero__coords-sep" aria-hidden="true">/</span>
            <span>${escapeHtml(copy.heroMetaNuclei)}</span>
          </div>
          <button type="button" class="scroll-cue" data-scroll-to="landing-intro">
            <span class="scroll-cue__label">${escapeHtml(copy.scrollCue)}</span>
            <span class="scroll-cue__arrow" aria-hidden="true">↓</span>
          </button>
        </div>
      </section>

      <section
        class="landing-section landing-intro"
        id="landing-intro"
        aria-labelledby="landing-intro-heading"
        data-reveal
      >
        <div class="slide-section__header">
          <div class="slide-section__rule" aria-hidden="true"></div>
          <h2 id="landing-intro-heading" class="slide-section__label">
            ${escapeHtml(copy.introSectionLabel)}
          </h2>
        </div>

        <div class="landing-intro__layout">
          <aside class="landing-intro__aside" aria-label="${escapeHtml(copy.introSectionLabel)}">
            <dl class="intro-meta">
              <div class="intro-meta__item">
                <dt class="intro-meta__term">${escapeHtml(copy.introMetaOriginLabel)}</dt>
                <dd class="intro-meta__desc">${escapeHtml(copy.introMetaOriginValue)}</dd>
              </div>
              <div class="intro-meta__item">
                <dt class="intro-meta__term">${escapeHtml(copy.introMetaSpanLabel)}</dt>
                <dd class="intro-meta__desc">${escapeHtml(copy.introMetaSpanValue)}</dd>
              </div>
              <div class="intro-meta__item">
                <dt class="intro-meta__term">${escapeHtml(copy.introMetaStructureLabel)}</dt>
                <dd class="intro-meta__desc">${escapeHtml(copy.introMetaStructureValue)}</dd>
              </div>
            </dl>
          </aside>

          <div class="landing-intro__body">
            ${introParagraphsHtml}
          </div>
        </div>
      </section>

      <section
        class="landing-section landing-percorsi"
        id="landing-percorsi"
        aria-labelledby="landing-percorsi-heading"
        data-reveal
      >
        <div class="slide-section__header">
          <div class="slide-section__rule" aria-hidden="true"></div>
          <h2 id="landing-percorsi-heading" class="slide-section__label">
            ${escapeHtml(copy.percorsiSectionLabel)}
          </h2>
        </div>

        <div class="landing-percorsi__intro">
          <p class="landing-percorsi__heading">${escapeHtml(copy.percorsiSectionHeading)}</p>
          <p class="landing-percorsi__hint">${escapeHtml(copy.percorsiSectionHint)}</p>
        </div>

        <div class="percorsi-grid">
          ${cardsHtml}
        </div>
      </section>

      <section
        class="landing-section landing-about"
        id="landing-about"
        aria-labelledby="landing-about-heading"
        data-reveal
      >
        <div class="slide-section__header">
          <div class="slide-section__rule" aria-hidden="true"></div>
          <h2 id="landing-about-heading" class="slide-section__label">
            ${escapeHtml(copy.aboutSectionLabel)}
          </h2>
        </div>

        <div class="landing-about__layout">
          <div class="landing-about__copy">
            <p class="landing-about__lead">${escapeHtml(copy.aboutLead)}</p>
            <p class="landing-about__body">${escapeHtml(copy.aboutBody)}</p>
          </div>

          <div class="landing-about__team" aria-labelledby="landing-team-heading">
            <h3 id="landing-team-heading" class="landing-about__sublabel">
              ${escapeHtml(copy.teamSubheading)}
            </h3>
            <ul class="team-list">
              ${TEAM_MEMBERS.map((member) => {
                const role = member.role?.[lang];
                return `
                  <li class="team-member">
                    <span class="team-member__index">${escapeHtml(member.index)}</span>
                    <div class="team-member__info">
                      <span class="team-member__name">${escapeHtml(member.name)}</span>
                      ${role ? `<span class="team-member__role">${escapeHtml(role)}</span>` : ""}
                    </div>
                  </li>
                `;
              }).join("")}
            </ul>
          </div>
        </div>
      </section>
    </main>

    <footer class="landing-footer">
      <span>${escapeHtml(copy.footerLeft)}</span>
      <span>${escapeHtml(copy.footerRight)}</span>
    </footer>
  `;
}
