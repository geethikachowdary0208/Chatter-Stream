/**
 * Chatter Stream — Client-Side Interactivity
 * Handles character counting, image previews, modals, dropdowns,
 * clipboard sharing, and progressive AJAX interactions.
 */

document.addEventListener("DOMContentLoaded", () => {
  const csrfMeta = document.querySelector('meta[name="csrf-token"]');
  const csrfToken = csrfMeta ? csrfMeta.getAttribute("content") : "";

  /* ----------------------------------------------------------------------
     Toast Helper
     ---------------------------------------------------------------------- */
  const actionToast = document.getElementById("action-toast");
  let toastTimer = null;

  function showToast(message) {
    if (!actionToast) return;
    actionToast.textContent = message;
    actionToast.hidden = false;
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => {
      actionToast.hidden = true;
    }, 2800);
  }

  /* Dismiss server flash banners */
  document.querySelectorAll(".flash-close").forEach((btn) => {
    btn.addEventListener("click", () => {
      const toast = btn.closest(".flash-toast");
      if (toast) toast.remove();
    });
  });
  setTimeout(() => {
    document.querySelectorAll(".flash-toast").forEach((el) => el.remove());
  }, 5500);

  /* ----------------------------------------------------------------------
     Landing Mobile Navbar Toggle
     ---------------------------------------------------------------------- */
  const landingMenuBtn = document.getElementById("landing-menu-btn");
  const landingNav = document.getElementById("landing-nav");
  if (landingMenuBtn && landingNav) {
    landingMenuBtn.addEventListener("click", () => {
      landingNav.classList.toggle("is-open");
    });
  }

  /* ----------------------------------------------------------------------
     Live Character Counter (280 chars max)
     ---------------------------------------------------------------------- */
  function bindCharCounter(textarea) {
    const form = textarea.closest("form");
    if (!form) return;
    const counter = form.querySelector("[data-char-counter]");
    if (!counter) return;

    const update = () => {
      const remaining = 280 - textarea.value.length;
      counter.textContent = remaining;
      counter.classList.toggle("is-warn", remaining <= 30 && remaining > 0);
      counter.classList.toggle("is-limit", remaining <= 0);
    };

    textarea.addEventListener("input", update);
    update();
  }

  document.querySelectorAll("[data-char-input]").forEach(bindCharCounter);

  /* ----------------------------------------------------------------------
     Image Upload Preview & Removal
     ---------------------------------------------------------------------- */
  document.querySelectorAll("[data-image-input]").forEach((fileInput) => {
    const form = fileInput.closest("form");
    if (!form) return;
    const previewWrap = form.querySelector("[data-image-preview-wrap]");
    const previewImg = form.querySelector("[data-image-preview]");
    const removeBtn = form.querySelector("[data-remove-preview]");

    fileInput.addEventListener("change", () => {
      const file = fileInput.files && fileInput.files[0];
      if (!file) {
        if (previewWrap) previewWrap.hidden = true;
        return;
      }
      const reader = new FileReader();
      reader.onload = (evt) => {
        if (previewImg && previewWrap) {
          previewImg.src = evt.target.result;
          previewWrap.hidden = false;
        }
      };
      reader.readAsDataURL(file);
    });

    if (removeBtn) {
      removeBtn.addEventListener("click", () => {
        fileInput.value = "";
        if (previewImg) previewImg.src = "";
        if (previewWrap) previewWrap.hidden = true;
      });
    }
  });

  /* ----------------------------------------------------------------------
     Composer Interactive Drawers (GIF, Poll, Feeling)
     ---------------------------------------------------------------------- */
  document.addEventListener("click", (e) => {
    const toggleBtn = e.target.closest("[data-toggle-drawer]");
    if (toggleBtn) {
      const form = toggleBtn.closest("form");
      if (!form) return;
      const targetName = toggleBtn.dataset.toggleDrawer;
      const drawers = form.querySelectorAll("[data-drawer]");
      drawers.forEach((d) => {
        if (d.dataset.drawer === targetName) {
          d.hidden = !d.hidden;
        } else {
          d.hidden = true;
        }
      });
      return;
    }

    const insertBtn = e.target.closest("[data-insert-text]");
    if (insertBtn) {
      const form = insertBtn.closest("form");
      const textarea = form ? form.querySelector("[data-char-input]") : null;
      if (!textarea) return;
      const addition = insertBtn.dataset.insertText;
      if (textarea.value.length + addition.length <= 280) {
        textarea.value = textarea.value + addition;
        textarea.dispatchEvent(new Event("input"));
        textarea.focus();
      } else {
        showToast("Not enough characters remaining (280 max).");
      }
      const drawer = insertBtn.closest("[data-drawer]");
      if (drawer) drawer.hidden = true;
      return;
    }

    const pollBtn = e.target.closest("[data-insert-poll]");
    if (pollBtn) {
      const form = pollBtn.closest("form");
      const textarea = form ? form.querySelector("[data-char-input]") : null;
      const optA = form ? form.querySelector("[data-poll-opt-a]") : null;
      const optB = form ? form.querySelector("[data-poll-opt-b]") : null;
      if (!textarea || !optA || !optB) return;

      const a = optA.value.trim();
      const b = optB.value.trim();
      if (!a || !b) {
        showToast("Enter both poll options first.");
        return;
      }

      const pollText = `\n📊 Poll: [A] ${a}  |  [B] ${b}`;
      if (textarea.value.length + pollText.length <= 280) {
        textarea.value = textarea.value.trimEnd() + pollText;
        textarea.dispatchEvent(new Event("input"));
        optA.value = "";
        optB.value = "";
        const drawer = pollBtn.closest("[data-drawer]");
        if (drawer) drawer.hidden = true;
      } else {
        showToast("Poll options exceed 280 characters.");
      }
    }
  });

  /* ----------------------------------------------------------------------
     Modals (Compose Modal & Delete Confirmation Modal)
     ---------------------------------------------------------------------- */
  const composeModal = document.getElementById("compose-modal");
  const deleteModal = document.getElementById("delete-modal");
  const deleteConfirmForm = document.getElementById("delete-confirm-form");

  document.querySelectorAll("[data-open-compose]").forEach((btn) => {
    btn.addEventListener("click", () => {
      if (!composeModal) return;
      composeModal.hidden = false;
      const textarea = composeModal.querySelector("textarea");
      if (textarea) textarea.focus();
    });
  });

  document.querySelectorAll("[data-close-modal]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const backdrop = btn.closest(".cs-modal-backdrop");
      if (backdrop) backdrop.hidden = true;
    });
  });

  document.querySelectorAll(".cs-modal-backdrop").forEach((backdrop) => {
    backdrop.addEventListener("click", (e) => {
      if (e.target === backdrop) backdrop.hidden = true;
    });
  });

  document.addEventListener("click", (e) => {
    const deleteTrigger = e.target.closest("[data-delete-url]");
    if (deleteTrigger && deleteModal && deleteConfirmForm) {
      deleteConfirmForm.setAttribute("action", deleteTrigger.dataset.deleteUrl);
      deleteModal.hidden = false;
      const dropdown = deleteTrigger.closest(".post-dropdown");
      if (dropdown) dropdown.hidden = true;
    }
  });

  /* ----------------------------------------------------------------------
     Post Dropdown Menus
     ---------------------------------------------------------------------- */
  document.addEventListener("click", (e) => {
    const toggleBtn = e.target.closest("[data-toggle-menu]");
    if (toggleBtn) {
      const menu = toggleBtn.closest(".post-menu");
      const dropdown = menu ? menu.querySelector(".post-dropdown") : null;
      if (dropdown) {
        const wasHidden = dropdown.hidden;
        document.querySelectorAll(".post-dropdown").forEach((d) => (d.hidden = true));
        dropdown.hidden = !wasHidden;
      }
      return;
    }

    if (!e.target.closest(".post-menu")) {
      document.querySelectorAll(".post-dropdown").forEach((d) => (d.hidden = true));
    }
  });

  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
      document.querySelectorAll(".cs-modal-backdrop").forEach((m) => (m.hidden = true));
      document.querySelectorAll(".post-dropdown").forEach((d) => (d.hidden = true));
    }
  });

  function triggerPop(btn) {
    btn.classList.remove("is-pop");
    void btn.offsetWidth;
    btn.classList.add("is-pop");
  }

  /* ----------------------------------------------------------------------
     Like Toggle (AJAX)
     ---------------------------------------------------------------------- */
  document.addEventListener("click", async (e) => {
    const btn = e.target.closest(".like-btn[data-like-url]");
    if (!btn) return;
    btn.disabled = true;

    try {
      const resp = await fetch(btn.dataset.likeUrl, {
        method: "POST",
        headers: {
          "X-CSRFToken": csrfToken,
          "X-Requested-With": "XMLHttpRequest",
          Accept: "application/json",
        },
      });
      if (!resp.ok) throw new Error("Like request failed");
      const data = await resp.json();

      const icon = btn.querySelector("i");
      const countEl = btn.querySelector("[data-like-count]");
      btn.classList.toggle("is-active", data.liked);
      if (data.liked) triggerPop(btn);
      if (icon) {
        icon.className = data.liked ? "bi bi-heart-fill" : "bi bi-heart";
      }
      if (countEl) {
        countEl.textContent = data.likes_count;
      }
    } catch (err) {
      showToast("Unable to update like right now.");
    } finally {
      btn.disabled = false;
    }
  });

  /* ----------------------------------------------------------------------
     Repost Toggle (AJAX)
     ---------------------------------------------------------------------- */
  document.addEventListener("click", async (e) => {
    const btn = e.target.closest(".repost-btn[data-repost-url]");
    if (!btn) return;
    btn.disabled = true;

    try {
      const resp = await fetch(btn.dataset.repostUrl, {
        method: "POST",
        headers: {
          "X-CSRFToken": csrfToken,
          "X-Requested-With": "XMLHttpRequest",
          Accept: "application/json",
        },
      });
      if (!resp.ok) throw new Error("Repost request failed");
      const data = await resp.json();

      const countEl = btn.querySelector("[data-repost-count]");
      btn.classList.toggle("is-active", data.reposted);
      if (data.reposted) triggerPop(btn);
      if (countEl) countEl.textContent = data.reposts_count;
      showToast(data.reposted ? "Reposted to your stream." : "Repost removed.");
    } catch (err) {
      showToast("Unable to update repost right now.");
    } finally {
      btn.disabled = false;
    }
  });

  /* ----------------------------------------------------------------------
     Bookmark Toggle (AJAX)
     ---------------------------------------------------------------------- */
  document.addEventListener("click", async (e) => {
    const btn = e.target.closest(".bookmark-btn[data-bookmark-url]");
    if (!btn) return;
    btn.disabled = true;

    try {
      const resp = await fetch(btn.dataset.bookmarkUrl, {
        method: "POST",
        headers: {
          "X-CSRFToken": csrfToken,
          "X-Requested-With": "XMLHttpRequest",
          Accept: "application/json",
        },
      });
      if (!resp.ok) throw new Error("Bookmark request failed");
      const data = await resp.json();

      const icon = btn.querySelector("i");
      btn.classList.toggle("is-active", data.bookmarked);
      if (data.bookmarked) triggerPop(btn);
      if (icon) {
        icon.className = data.bookmarked ? "bi bi-bookmark-fill" : "bi bi-bookmark";
      }
      showToast(data.bookmarked ? "Saved to your bookmarks." : "Removed from bookmarks.");
    } catch (err) {
      showToast("Unable to update bookmark right now.");
    } finally {
      btn.disabled = false;
    }
  });

  /* ----------------------------------------------------------------------
     Share Post Link (Copy to Clipboard)
     ---------------------------------------------------------------------- */
  document.addEventListener("click", async (e) => {
    const btn = e.target.closest(".share-btn[data-share-url]");
    if (!btn) return;
    const shareUrl = btn.dataset.shareUrl;

    try {
      if (navigator.clipboard && navigator.clipboard.writeText) {
        await navigator.clipboard.writeText(shareUrl);
      } else {
        const temp = document.createElement("input");
        temp.value = shareUrl;
        document.body.appendChild(temp);
        temp.select();
        document.execCommand("copy");
        document.body.removeChild(temp);
      }
      showToast("Post link copied to clipboard.");
    } catch (err) {
      showToast("Copy failed. You can copy the URL from the post view.");
    }
  });

  /* ----------------------------------------------------------------------
     Inline Comments Drawer & AJAX Submit / Delete
     ---------------------------------------------------------------------- */
  document.addEventListener("click", (e) => {
    const toggleBtn = e.target.closest("[data-toggle-comments]");
    if (!toggleBtn) return;
    const postId = toggleBtn.dataset.toggleComments;
    const drawer = document.getElementById(`comments-drawer-${postId}`);
    if (drawer) {
      drawer.hidden = !drawer.hidden;
      if (!drawer.hidden) {
        const input = drawer.querySelector(".comment-input");
        if (input) input.focus();
      }
    }
  });

  function escapeHtml(text) {
    const div = document.createElement("div");
    div.textContent = text;
    return div.innerHTML;
  }

  document.addEventListener("submit", async (e) => {
    const form = e.target.closest("form[data-ajax-comment]");
    if (!form) return;
    e.preventDefault();

    const postId = form.dataset.ajaxComment;
    const input = form.querySelector('input[name="content"]');
    const content = input ? input.value.trim() : "";
    if (!content) return;

    const submitBtn = form.querySelector('button[type="submit"]');
    if (submitBtn) submitBtn.disabled = true;

    try {
      const formData = new FormData(form);
      const resp = await fetch(form.action, {
        method: "POST",
        headers: {
          "X-CSRFToken": csrfToken,
          "X-Requested-With": "XMLHttpRequest",
          Accept: "application/json",
        },
        body: formData,
      });

      if (!resp.ok) throw new Error("Reply failed");
      const data = await resp.json();

      const list = document.querySelector(`[data-comments-list="${postId}"]`);
      const emptyMsg = document.querySelector(`[data-empty-msg="${postId}"]`);
      if (emptyMsg) emptyMsg.remove();

      if (list) {
        const avatarHtml = data.author_avatar
          ? `<img src="/static/uploads/${escapeHtml(data.author_avatar)}" alt="${escapeHtml(data.author_name)}" class="avatar avatar-sm">`
          : `<span class="avatar avatar-fallback avatar-sm" style="background-color: ${escapeHtml(data.author_accent)}">${escapeHtml(data.author_initials)}</span>`;

        const item = document.createElement("div");
        item.className = "comment-item";
        item.id = `comment-${data.id}`;
        item.innerHTML = `
          <a href="/u/${escapeHtml(data.author_username)}" class="comment-avatar-link">${avatarHtml}</a>
          <div class="comment-bubble">
            <div class="comment-meta">
              <a href="/u/${escapeHtml(data.author_username)}" class="comment-author">${escapeHtml(data.author_name)}</a>
              <span class="comment-handle">@${escapeHtml(data.author_username)} &middot; ${escapeHtml(data.created_at)}</span>
              <form action="/comments/${data.id}/delete" method="POST" class="inline-form comment-delete-form" data-ajax-delete-comment="${data.id}" data-post-id="${postId}">
                <input type="hidden" name="csrf_token" value="${escapeHtml(csrfToken)}">
                <button type="submit" class="comment-delete-btn" title="Delete comment" aria-label="Delete comment">
                  <i class="bi bi-trash3"></i>
                </button>
              </form>
            </div>
            <p class="comment-text">${escapeHtml(data.content)}</p>
          </div>
        `;
        list.appendChild(item);
      }

      const countEl = document.querySelector(`[data-comment-count="${postId}"]`);
      if (countEl) countEl.textContent = data.comments_count;

      if (input) input.value = "";
    } catch (err) {
      showToast("Could not post your reply.");
    } finally {
      if (submitBtn) submitBtn.disabled = false;
    }
  });

  document.addEventListener("submit", async (e) => {
    const form = e.target.closest("form[data-ajax-delete-comment]");
    if (!form) return;
    e.preventDefault();

    const commentId = form.dataset.ajaxDeleteComment;
    const postId = form.dataset.postId;

    try {
      const resp = await fetch(form.action, {
        method: "POST",
        headers: {
          "X-CSRFToken": csrfToken,
          "X-Requested-With": "XMLHttpRequest",
          Accept: "application/json",
        },
      });
      if (!resp.ok) throw new Error("Delete failed");
      const data = await resp.json();

      const item = document.getElementById(`comment-${commentId}`);
      if (item) item.remove();

      const countEl = document.querySelector(`[data-comment-count="${postId}"]`);
      if (countEl) countEl.textContent = data.comments_count;
    } catch (err) {
      showToast("Unable to delete comment.");
    }
  });

  /* ----------------------------------------------------------------------
     Follow / Unfollow Toggle (AJAX)
     ---------------------------------------------------------------------- */
  document.addEventListener("submit", async (e) => {
    const form = e.target.closest("form[data-ajax-follow]");
    if (!form) return;
    e.preventDefault();

    const username = form.dataset.ajaxFollow;
    const btn = form.querySelector(".follow-btn");
    if (btn) btn.disabled = true;

    try {
      const resp = await fetch(form.action, {
        method: "POST",
        headers: {
          "X-CSRFToken": csrfToken,
          "X-Requested-With": "XMLHttpRequest",
          Accept: "application/json",
        },
      });
      if (!resp.ok) throw new Error("Follow failed");
      const data = await resp.json();

      document.querySelectorAll(`form[data-ajax-follow="${username}"] .follow-btn`).forEach((b) => {
        b.textContent = data.following ? "Following" : "Follow";
        b.classList.toggle("btn-primary", !data.following);
        b.classList.toggle("btn-outline", data.following);
      });

      const followersEl = document.querySelector(`[data-followers-count="${username}"]`);
      if (followersEl) followersEl.textContent = data.followers_count;

      showToast(data.following ? `Following @${username}` : `Unfollowed @${username}`);
    } catch (err) {
      showToast("Unable to update follow status.");
    } finally {
      if (btn) btn.disabled = false;
    }
  });
});
