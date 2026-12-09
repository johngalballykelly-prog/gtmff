// GTM for Founders: Diagnostic booking, request form and analytics events.
//
// Analytics: the Google tag (GA4 G-GKSSCLQS0J, Google Ads AW-18503579900) is in each page's <head>.
//   This file sends generate_lead and the Google Ads "Submit lead form" conversion when a
//   Diagnostic request is sent, and book_click when a Book button opens the booking page.
//   None of them include personal details.
const ADS_LEAD_CONVERSION = "AW-18503579900/ZXDSCNSz98gdEPzxmPdE";
// BOOKING_URL: a scheduling page (Calendly, Cal.com, Google Calendar booking page...).
//   While empty, every "Book" button scrolls to the request form instead.
// FORMSPREE_ID: the ID after /f/ in a Formspree form endpoint. Formspree emails each
//   request to the address set in its dashboard, so no address appears in this file.
//   While empty, the form opens the visitor's email app with the request filled in.
const BOOKING_URL = "https://cal.com/d/hk28E1LWaA6p5CT1fdNvPn/gtmdiag";
const FORMSPREE_ID = "mvkrgdez";

function track(name, params) {
  if (typeof window.gtag === "function") window.gtag("event", name, params || {});
}

if (BOOKING_URL) {
  document.querySelectorAll("[data-book]").forEach((a) => {
    a.href = BOOKING_URL;
    a.target = "_blank";
    a.rel = "noopener";
  });
}

document.addEventListener("click", (e) => {
  const a = e.target.closest("[data-book]");
  if (!a) return;
  track("book_click", {
    link_text: a.textContent.trim().replace(/\s+/g, " "),
    link_url: a.href,
    transport_type: "beacon",
  });
});

const form = document.getElementById("diag-form");
const status = document.getElementById("form-status");

if (form) {
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    status.className = "form-status";
    status.textContent = "";

    const missing = [...form.querySelectorAll("[required]")].filter((el) => !el.value.trim());
    const email = form.querySelector("#f-email");
    if (missing.length) {
      missing[0].focus();
      status.className = "form-status err";
      status.textContent = "Please add your name, company and work email.";
      return;
    }
    if (!email.checkValidity()) {
      email.focus();
      status.className = "form-status err";
      status.textContent = "That email address doesn't look right.";
      return;
    }

    const data = new FormData(form);
    if (data.get("_gotcha")) return; // bot
    data.set("_subject", `GTM Diagnostic request: ${data.get("company")}`);

    if (!FORMSPREE_ID) {
      const lines = [
        ["Name", "name"], ["Company", "company"], ["Email", "email"], ["Phone", "phone"],
        ["Title / role", "role"], ["Funding stage", "stage"], ["Sales playbook today", "playbook"],
        ["What's on my mind", "message"],
      ].map(([label, key]) => `${label}: ${data.get(key) || "-"}`);
      const subject = `GTM Diagnostic request: ${data.get("company")}`;
      window.location.href = `mailto:info@gtmforfounders.com?subject=${encodeURIComponent(subject)}&body=${encodeURIComponent(lines.join("\n"))}`;
      status.className = "form-status ok";
      status.textContent = "Your email app should open with the request filled in. Just press send.";
      return;
    }

    const button = form.querySelector("button[type=submit]");
    button.disabled = true;
    try {
      const res = await fetch(`https://formspree.io/f/${FORMSPREE_ID}`, {
        method: "POST",
        body: data,
        headers: { Accept: "application/json" },
      });
      if (!res.ok) {
        const body = await res.json().catch(() => ({}));
        const msg = (body.errors || []).map((e) => e.message).join(" ");
        throw new Error(msg || String(res.status));
      }
      track("generate_lead", {
        form_name: "gtm_diagnostic",
        funding_stage: data.get("stage") || "not_given",
        has_playbook: data.get("playbook") || "not_given",
      });
      track("conversion", { send_to: ADS_LEAD_CONVERSION });
      form.reset();
      status.className = "form-status ok";
      status.textContent = "Thanks. We'll reply soon to set a time.";
    } catch (err) {
      status.className = "form-status err";
      status.textContent = /^\d+$/.test(err.message) || !err.message
        ? "That didn't send. Please email info@gtmforfounders.com instead."
        : `That didn't send: ${err.message}`;
    } finally {
      button.disabled = false;
    }
  });
}
