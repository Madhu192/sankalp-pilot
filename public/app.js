// Calls the FastAPI backend. Same origin, so no CORS setup is needed.
const form = document.getElementById("ask");
const status = document.getElementById("status");

form.addEventListener("submit", async (e) => {
  e.preventDefault();
  const question = document.getElementById("q").value.trim();
  if (!question) return;
  status.textContent = "Thinking...";
  try {
    const res = await fetch("/api/ask", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question }),
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.error || `Server returned ${res.status}`);
    document.getElementById("answer").textContent = data.answer;
    document.getElementById("evidence").textContent = data.evidence.join("\n\n") || "No tool was called.";
    document.getElementById("out").hidden = false;
    status.textContent = `${data.model_calls} model call(s)`;
  } catch (err) {
    status.textContent = `Something went wrong: ${err.message}. Check /api/health and the logs.`;
  }
});

const claimForm = document.getElementById("claim-form");

claimForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  const claimNo = document.getElementById("claim-no").value.trim();
  if (!claimNo) return;
  status.textContent = "Validating claim...";
  try {
    const res = await fetch("/api/validate-claim", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ claim_no: claimNo }),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || `Server returned ${res.status}`);

    document.getElementById("claim-outcome").textContent = `${data.outcome}: ${data.claim_no}`;
    const checks = data.window_check && data.quantity_check
      ? `<p><strong>Window:</strong> ${data.window_check.status} — ${data.window_check.reason}</p>
         <p><strong>Quantity:</strong> ${data.quantity_check.status} — ${data.quantity_check.reason}</p>
         <p><strong>Claim value:</strong> INR ${data.claim_value_inr || "not found"}</p>
         <p><strong>Earlier claims:</strong> ${data.earlier_claim_count || 0}</p>`
      : `<p>${data.reason || "No matching claim record."}</p>`;
    document.getElementById("claim-details").innerHTML = checks;
    document.getElementById("claim-out").hidden = false;
    status.textContent = data.human_action_owner ? `Human decision owner: ${data.human_action_owner}` : "";
  } catch (err) {
    status.textContent = `Something went wrong: ${err.message}`;
  }
});

const expiryForm = document.getElementById("expiry-form");

expiryForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  const cnfCode = document.getElementById("cnf-code").value.trim();
  status.textContent = "Reviewing expiry risk...";
  try {
    const res = await fetch("/api/expiry-risk", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ cnf_code: cnfCode, limit: 25 }),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || `Server returned ${res.status}`);

    document.getElementById("expiry-summary").textContent =
      `Expiry risk: ${data.item_count} review items at ${data.snapshot_date}`;

    const list = document.getElementById("expiry-list");
    list.replaceChildren();
    if (!data.items.length) {
      const empty = document.createElement("p");
      empty.textContent = "No BLOCKED or REVIEW batch positions found.";
      list.appendChild(empty);
    } else {
      data.items.forEach((item) => {
        const row = document.createElement("p");
        row.textContent = `${item.risk.status} | ${item.cnf_code} | ${item.sku_code} | batch ${item.batch_no} | `
          + `expiry ${item.expiry_date} | ${item.quantity_packs} packs | INR ${item.value_inr} | ${item.risk.reason}`;
        list.appendChild(row);
      });
    }
    document.getElementById("expiry-out").hidden = false;
    status.textContent = `Human decision owner: ${data.human_action_owner}`;
  } catch (err) {
    status.textContent = `Something went wrong: ${err.message}`;
  }
});

const allocationForm = document.getElementById("allocation-form");

allocationForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  const cnfCode = document.getElementById("allocation-cnf").value.trim();
  status.textContent = "Reviewing territory allocation...";
  try {
    const res = await fetch("/api/territory-allocation", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ cnf_code: cnfCode, limit: 25 }),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || `Server returned ${res.status}`);

    document.getElementById("allocation-summary").textContent =
      `Allocation review: ${data.item_count} shortage/excess items at ${data.snapshot_date}`;
    const list = document.getElementById("allocation-list");
    list.replaceChildren();
    if (!data.items.length) {
      const empty = document.createElement("p");
      empty.textContent = "No shortage or excess position found under the policy thresholds.";
      list.appendChild(empty);
    } else {
      data.items.forEach((item) => {
        const row = document.createElement("p");
        row.textContent = `${item.allocation.status} | ${item.cnf_code} | ${item.sku_code} | `
          + `${item.quantity_packs} packs | ${item.months_cover} months cover | `
          + `INR ${item.value_inr} | ${item.recommended_review}`;
        list.appendChild(row);
      });
    }
    document.getElementById("allocation-out").hidden = false;
    status.textContent = `Human decision owner: ${data.human_action_owner}`;
  } catch (err) {
    status.textContent = `Something went wrong: ${err.message}`;
  }
});
