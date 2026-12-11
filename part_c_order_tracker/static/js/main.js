document.addEventListener("DOMContentLoaded", () => {
  document.querySelectorAll(".copy-reply-btn").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const targetId = btn.getAttribute("data-target");
      const textarea = document.getElementById(targetId);
      const statusEl = btn.parentElement.querySelector(".copy-status");
      if (!textarea) return;

      const text = textarea.value;
      try {
        if (navigator.clipboard && navigator.clipboard.writeText) {
          await navigator.clipboard.writeText(text);
        } else {
          textarea.select();
          document.execCommand("copy");
        }
        if (statusEl) {
          statusEl.textContent = "Copied to clipboard";
          setTimeout(() => {
            statusEl.textContent = "";
          }, 2000);
        }
      } catch (err) {
        if (statusEl) {
          statusEl.textContent = "Copy failed — please select and copy manually";
        }
      }
    });
  });

  document.querySelectorAll(".reset-reply-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      const targetId = btn.getAttribute("data-target");
      const textarea = document.getElementById(targetId);
      const statusEl = btn.parentElement.querySelector(".copy-status");
      if (!textarea) return;

      textarea.value = textarea.getAttribute("data-default") || "";
      if (statusEl) {
        statusEl.textContent = "Reset to suggested reply";
        setTimeout(() => {
          statusEl.textContent = "";
        }, 1500);
      }
    });
  });
});
