document.addEventListener("DOMContentLoaded", () => {

  // REMOVE: Simulated placeholder animation
  // The label is now fully controlled by Flask backend.

  // Open chatbot modal
  const chatbotButton = document.getElementById("chatbotButton");
  if (chatbotButton) {
    chatbotButton.addEventListener("click", () => {
      const chatbotModal = new bootstrap.Modal(document.getElementById("chatbotModal"));
      chatbotModal.show();
    });
  }

  // Weekly report button click
  const weeklyReportBtn = document.getElementById("weeklyReportBtn");
  if (weeklyReportBtn) {
    weeklyReportBtn.addEventListener("click", () => {
      alert("Weekly report generation will be added soon!");
    });
  }

});
