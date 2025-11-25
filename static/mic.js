// mic.js
// Utility functions to signal recording intent and provide user-friendly
// messages. Streamlit cannot be programmatically forced to open mic without
// a user gesture; these functions act as helpers to coordinate UI flows.

function startRecording() {
  // Put a visible hint in the DOM that the app should start listening.
  // The Streamlit page should show the native `audio_input` after user clicks.
  console.log("startRecording() called - please click the mic input in the page to grant permission.");
  // Dispatch a custom event so the page can react if it listens for it.
  try {
    window.dispatchEvent(new CustomEvent("ai_interview_start_record"));
  } catch (e) {
    // ignore
  }
}

function stopRecording() {
  console.log("stopRecording() called - stop listening.");
  try {
    window.dispatchEvent(new CustomEvent("ai_interview_stop_record"));
  } catch (e) {}
}

// Expose to window
window.startRecording = startRecording;
window.stopRecording = stopRecording;
