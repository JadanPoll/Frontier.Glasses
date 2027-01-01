/**
 * Frontier.Glasses — Single Source of Truth Version & GitHack Guard
 *
 * Adapted directly from JadanPoll/Frontier.3DMotionSuperSmashBros2/ui/js/version.js.
 * Sets window.GLASSES_VERSION, updates any [data-version-badge] element, and on
 * *.githack.com checks commits/main (at most once per 5 min per session unless
 * triggered manually) so refreshing always redirects to the latest commit SHA
 * on rawcdn.githack.com instead of serving stale cached files.
 */
(() => {
  'use strict';
  const REPO = 'JadanPoll/Frontier.3D_Printing_Anything';
  const BRANCH = 'main';
  const VERSION = '5.0.1';
  window.GLASSES_VERSION = VERSION;

  const shaRe = /\/([a-f0-9]{40})\//i;
  const currentShaMatch = location.pathname.match(shaRe);
  const currentSha = currentShaMatch ? currentShaMatch[1].toLowerCase() : null;

  function applyBadges(extra) {
    document.querySelectorAll('[data-version-badge]').forEach((badge) => {
      const shaText = currentSha ? ` · ${currentSha.slice(0, 7)}` : '';
      badge.textContent = `v${VERSION}${shaText}${extra ? ` · ${extra}` : ''}`;
      badge.title = currentSha
        ? `Pinned commit ${currentSha} (${REPO}@${BRANCH})`
        : `Version ${VERSION} (local / unpinned)`;
    });
  }

  function checkLatest(force = false) {
    const isGithack = /(^|\.)githack\.com$/i.test(location.hostname);
    if (!isGithack) {
      if (force) applyBadges('local');
      return;
    }

    const guardKey = 'glasses.latestCheck.global';
    const lastCheck = Number(sessionStorage.getItem(guardKey) || 0);
    if (!force && Date.now() - lastCheck < 5 * 60 * 1000) return;

    sessionStorage.setItem(guardKey, String(Date.now()));
    fetch(`https://api.github.com/repos/${REPO}/commits/${BRANCH}`, {
      cache: 'no-store',
      headers: { Accept: 'application/vnd.github+json' },
    })
      .then((r) => (r.ok ? r.json() : null))
      .then((data) => {
        const latestSha = data && typeof data.sha === 'string' ? data.sha.toLowerCase() : null;
        if (!latestSha || !/^[a-f0-9]{40}$/.test(latestSha)) return;
        if (currentSha === latestSha) {
          applyBadges('latest');
          return;
        }

        const marker = '/Frontier.3D_Printing_Anything/';
        const idx = location.pathname.indexOf(marker);
        if (idx === -1) return;
        const afterRepo = location.pathname.slice(idx + marker.length);
        const relPath = afterRepo.replace(/^(?:refs\/heads\/[^/]+\/|[a-f0-9]{40}\/|main\/)/i, '');
        const target = `https://rawcdn.githack.com/${REPO}/${latestSha}/${relPath}${location.search}${location.hash}`;
        if (target !== location.href) location.replace(target);
      })
      .catch(() => {
        // Offline or rate-limited: stay on current copy silently.
      });
  }

  window.checkLatestGlassesCommit = () => checkLatest(true);

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', () => {
      applyBadges();
      checkLatest(false);
    }, { once: true });
  } else {
    applyBadges();
    checkLatest(false);
  }
})();
