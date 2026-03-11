document.addEventListener("DOMContentLoaded", () => {
  console.log("✅ WellMind JS Loaded");

  // ───────────────────────────────
  // 🔹 Sidebar Elements
  // ───────────────────────────────
  const sidebar = document.getElementById("sidebar");
  const overlay = document.getElementById("overlay");
  const hamburger = document.querySelector(".hamburger-btn");
  const icon = hamburger?.querySelector("i");
  const backBtn = document.getElementById("sidebar-back-btn");

  if (sidebar && overlay && hamburger) {
    const toggleSidebar = () => {
      sidebar.classList.toggle("active");
      overlay.classList.toggle("active");
      if (sidebar.classList.contains("active")) {
        icon?.classList.replace("bi-list", "bi-x-lg");
      } else {
        icon?.classList.replace("bi-x-lg", "bi-list");
      }
    };

    const closeSidebar = () => {
      sidebar.classList.remove("active");
      overlay.classList.remove("active");
      icon?.classList.replace("bi-x-lg", "bi-list");
    };

    hamburger.addEventListener("click", toggleSidebar);
    overlay?.addEventListener("click", closeSidebar);
    backBtn?.addEventListener("click", closeSidebar);

    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape") closeSidebar();
    });

    document.querySelectorAll("#sidebar a").forEach(link => {
      link.addEventListener("click", closeSidebar);
    });
  } else {
    console.warn("⚠️ Sidebar elements not found on this page");
  }

  // ───────────────────────────────
  // 🔹 Flash Messages (Server-side Auto Hide)
  // ───────────────────────────────
  document.querySelectorAll(".flash-message").forEach(alert => {
    setTimeout(() => {
      alert.style.animation = "fadeOutUp 0.6s ease forwards";
      setTimeout(() => alert.remove(), 600);
    }, 3000);
  });

  // ───────────────────────────────
  // 🔹 DASS-21 Form Validation (Client-side)
  // ───────────────────────────────
  const dassForm = document.getElementById("dassForm");
  if (dassForm) {
    dassForm.addEventListener("submit", function (event) {
      if (!this.checkValidity()) {
        event.preventDefault();
        event.stopPropagation();
        showFlashMessage("⚠️ Please fill out all required fields before submitting.", "warning");
      }
      this.classList.add("was-validated");
    });
  }

  // ───────────────────────────────
  // 🔹 Function: Show Flash Message (Non-blocking)
  // ───────────────────────────────
  function showFlashMessage(message, category = "warning") {
    // Remove any existing flash messages
    document.querySelectorAll(".flash-message").forEach(el => el.remove());

    // Create new flash message
    const flash = document.createElement("div");
    flash.className = `alert alert-${category} flash-message shadow-lg`;
    flash.textContent = message;

    // ✅ Position correctly below navbar, but not blocking sidebar
    Object.assign(flash.style, {
      position: "fixed",
      top: "85px",
      left: "32%",
      transform: "translateX(-50%)",
      zIndex: "9000", // 🟢 Below sidebar (13000) but above page content
      pointerEvents: "none", // 🟢 ensures sidebar & overlay clicks still work
      minWidth: "300px",
      maxWidth: "90vw",
      textAlign: "center",
      borderRadius: "10px",
      padding: "12px 20px",
      fontWeight: "500",
      boxShadow: "0 4px 16px rgba(0, 0, 0, 0.25)",
      opacity: "1",
      transition: "opacity 0.5s ease",
      backgroundColor: category === "warning" ? "#fff3cd"
        : category === "success" ? "#d1e7dd"
        : "#f8d7da",
      color: category === "warning" ? "#664d03"
        : category === "success" ? "#0f5132"
        : "#842029"
    });

    // Add it to the DOM
    document.body.prepend(flash);

    // Auto hide after 3 seconds
    setTimeout(() => {
      flash.style.opacity = "0";
      setTimeout(() => flash.remove(), 500);
    }, 3000);
  }
});
