document.addEventListener("DOMContentLoaded", () => {
  const input = document.getElementById("docx_file");
  const label = document.getElementById("file-label");

  if (input && label) {
    input.addEventListener("change", () => {
      if (input.files && input.files.length > 0) {
        label.textContent = input.files[0].name;
      }
    });
  }
});
