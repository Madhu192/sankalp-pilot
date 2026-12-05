// Calls the FastAPI backend. Same origin, so no CORS setup is needed.
const form = document.getElementById("ask");
const status = document.getElementById("status");
const numberFormat = new Intl.NumberFormat("en-IN", { maximumFractionDigits: 2 });
const moneyFormat = new Intl.NumberFormat("en-IN", {
  style: "currency",
  currency: "INR",
  maximumFractionDigits: 2,
});
const PAGE_SIZE = 10;
let expiryOffset = 0;
let expiryFilter = "";
let allocationOffset = 0;
let allocationFilter = "";

function addText(parent, tag, className, text) {
  const element = document.createElement(tag);
  if (className) element.className = className;
  element.textContent = text;
  parent.appendChild(element);
  return element;
}

function addDetail(parent, label, value) {
  const detail = document.createElement("div");
  detail.className = "result-detail";
  addText(detail, "span", "result-label", label);
  addText(detail, "strong", "", value);
  parent.appendChild(detail);
}

function clearList(element) {
  element.replaceChildren();
}

function formatDate(value) {
  if (!value) return "date unavailable";
  const date = new Date(`${value}T00:00:00`);
  return Number.isNaN(date.getTime())
    ? value
    : new Intl.DateTimeFormat("en-GB", { day: "numeric", month: "short", year: "numeric" }).format(date);
}

function outcomeCopy(outcome) {
  const copy = {
    PASS: { label: "Checks passed", className: "pass" },
    REJECT: { label: "Does not meet policy", className: "reject" },
    REVIEW: { label: "Review required", className: "review" },
    NEEDS_PERSON: { label: "Needs a person", className: "needs-person" },
    SHORTAGE: { label: "Shortage", className: "shortage" },
    EXCESS: { label: "Excess stock", className: "excess" },
    BLOCKED: { label: "Block and review", className: "blocked" },
    MONITOR: { label: "Monitor", className: "monitor" },
  };
  return copy[outcome] || { label: outcome || "Review", className: "review" };
}

function addBadge(parent, outcome) {
  const copy = outcomeCopy(outcome);
  addText(parent, "span", `status-badge ${copy.className}`, copy.label);
}

function setSummary(element, title, detail) {
  element.replaceChildren();
  addText(element, "span", "summary-title", title);
  addText(element, "span", "summary-detail", detail);
}

function updatePagination(prefix, data) {
  const nav = document.getElementById(`${prefix}-pagination`);
  const pageSize = data.page_size || PAGE_SIZE;
  const offset = data.offset || 0;
  const total = data.item_count || 0;
  const currentPage = Math.floor(offset / pageSize) + 1;
  const totalPages = Math.max(1, Math.ceil(total / pageSize));

  nav.hidden = total <= pageSize;
  document.getElementById(`${prefix}-prev`).disabled = offset <= 0;
  document.getElementById(`${prefix}-next`).disabled = !data.has_more;
  document.getElementById(`${prefix}-page-info`).textContent = `Page ${currentPage} of ${totalPages}`;
}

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

    const outcome = document.getElementById("claim-outcome");
    outcome.replaceChildren();
    addBadge(outcome, data.outcome);
    addText(outcome, "span", "result-title", data.found ? `Claim ${data.claim_no}` : "Claim not found");

    const details = document.getElementById("claim-details");
    clearList(details);
    if (!data.found) {
      addText(details, "p", "result-message", data.reason || "No matching claim was found in the records.");
    } else {
      const message = data.outcome === "PASS"
        ? "The available policy and quantity checks passed. This is not a credit approval."
        : data.outcome === "REJECT"
          ? "At least one check is outside the stated policy. Commercial Finance should confirm the claim decision."
          : data.outcome === "REVIEW"
            ? "A previous claim for this stockist, SKU and batch was found. Check the claim and credit-note history before deciding."
            : "Some required information could not be matched. Please verify the source records before deciding.";
      addText(details, "p", "result-message", message);

      const checks = document.createElement("div");
      checks.className = "result-grid";
      if (data.window_check) {
        const check = document.createElement("div");
        check.className = "check-item";
        addBadge(check, data.window_check.status);
        addText(check, "strong", "check-title", "Claim date window");
        addText(check, "p", "check-description", data.window_check.reason);
        if (data.window_check.rule) addText(check, "span", "source-reference", data.window_check.rule);
        checks.appendChild(check);
      }
      if (data.quantity_check) {
        const check = document.createElement("div");
        check.className = "check-item";
        addBadge(check, data.quantity_check.status);
        addText(check, "strong", "check-title", "Claimed quantity");
        addText(check, "p", "check-description", data.quantity_check.reason);
        if (data.quantity_check.rule) addText(check, "span", "source-reference", data.quantity_check.rule);
        checks.appendChild(check);
      }
      details.appendChild(checks);

      const facts = document.createElement("div");
      facts.className = "result-grid result-facts";
      addDetail(facts, "Claim value", data.claim_value_inr ? moneyFormat.format(Number(data.claim_value_inr)) : "Not available");
      addDetail(facts, "Claimed quantity", `${numberFormat.format(data.claimed_quantity || 0)} packs`);
      addDetail(facts, "Allowed quantity", data.allowed_quantity === null ? "Could not verify" : `${numberFormat.format(data.allowed_quantity)} packs`);
      addDetail(facts, "Earlier matching claims", numberFormat.format(data.earlier_claim_count || 0));
      details.appendChild(facts);
      addText(details, "p", "review-owner", `Decision owner: ${data.human_action_owner}. This tool does not approve claims or issue credit notes.`);
    }
    document.getElementById("claim-out").hidden = false;
    status.textContent = "";
  } catch (err) {
    status.textContent = `Something went wrong: ${err.message}`;
  }
});

const expiryForm = document.getElementById("expiry-form");

document.getElementById("expiry-prev").addEventListener("click", () => {
  expiryOffset = Math.max(0, expiryOffset - PAGE_SIZE);
  expiryForm.requestSubmit();
});

document.getElementById("expiry-next").addEventListener("click", () => {
  expiryOffset += PAGE_SIZE;
  expiryForm.requestSubmit();
});

expiryForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  const cnfCode = document.getElementById("cnf-code").value.trim();
  if (cnfCode !== expiryFilter) {
    expiryFilter = cnfCode;
    expiryOffset = 0;
  }
  status.textContent = "Reviewing expiry risk...";
  try {
    const res = await fetch("/api/expiry-risk", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ cnf_code: cnfCode, limit: PAGE_SIZE, offset: expiryOffset }),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || `Server returned ${res.status}`);

    setSummary(
      document.getElementById("expiry-summary"),
      data.item_count ? `${data.item_count} batches need attention` : "No batches need expiry review",
      `Latest stock snapshot: ${formatDate(data.snapshot_date)} · showing ${data.items.length} of ${data.item_count} flagged batches`,
    );

    const list = document.getElementById("expiry-list");
    list.replaceChildren();
    if (!data.items.length) {
      addText(list, "p", "empty-result", "No expired, blocked or 90-day review batches were found in this snapshot.");
    } else {
      data.items.forEach((item) => {
        const card = document.createElement("article");
        card.className = "result-card";
        const heading = document.createElement("div");
        heading.className = "result-card-heading";
        addBadge(heading, item.risk.status);
        addText(heading, "h3", "", `${item.cnf_city} (${item.cnf_code}) · ${item.sku_code}`);
        card.appendChild(heading);
        addText(card, "p", "result-message", item.risk.reason);
        const facts = document.createElement("div");
        facts.className = "result-grid result-facts";
        addDetail(facts, "Batch", item.batch_no);
        addDetail(facts, "Expiry date", item.expiry_date);
        addDetail(facts, "Quantity on hand", `${numberFormat.format(item.quantity_packs)} packs`);
        addDetail(facts, "Indicative value at PTS", moneyFormat.format(item.value_inr));
        if (item.months_cover !== null) addDetail(facts, "Current stock cover", `${numberFormat.format(item.months_cover)} months`);
        card.appendChild(facts);
        list.appendChild(card);
      });
    }
    addText(list, "p", "review-owner", `Review owner: ${data.human_action_owner}. The pilot does not block or move stock.`);
    updatePagination("expiry", data);
    document.getElementById("expiry-out").hidden = false;
    status.textContent = "";
  } catch (err) {
    status.textContent = `Something went wrong: ${err.message}`;
  }
});

const allocationForm = document.getElementById("allocation-form");

document.getElementById("allocation-prev").addEventListener("click", () => {
  allocationOffset = Math.max(0, allocationOffset - PAGE_SIZE);
  allocationForm.requestSubmit();
});

document.getElementById("allocation-next").addEventListener("click", () => {
  allocationOffset += PAGE_SIZE;
  allocationForm.requestSubmit();
});

allocationForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  const cnfCode = document.getElementById("allocation-cnf").value.trim();
  if (cnfCode !== allocationFilter) {
    allocationFilter = cnfCode;
    allocationOffset = 0;
  }
  status.textContent = "Reviewing territory allocation...";
  try {
    const res = await fetch("/api/territory-allocation", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ cnf_code: cnfCode, limit: PAGE_SIZE, offset: allocationOffset }),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || `Server returned ${res.status}`);

    setSummary(
      document.getElementById("allocation-summary"),
      data.item_count ? `${data.item_count} C&F/SKU positions need review` : "No shortage or excess positions found",
      `Latest stock snapshot: ${formatDate(data.snapshot_date)} · showing ${data.items.length} of ${data.item_count} flagged positions`,
    );
    const list = document.getElementById("allocation-list");
    list.replaceChildren();
    document.querySelector(".tool-panel--allocation").classList.toggle("is-expanded", data.item_count > 0);
    if (!data.items.length) {
      addText(list, "p", "empty-result", "All reviewed C&F/SKU positions are within the configured stock-cover range.");
    } else {
      const wrapper = document.createElement("div");
      wrapper.className = "allocation-table-wrap";
      const table = document.createElement("table");
      table.className = "allocation-table";
      table.setAttribute("aria-label", "C&F and SKU stock allocation review");
      const header = document.createElement("thead");
      const headerRow = document.createElement("tr");
      ["Position", "Status", "Stock cover", "Stock on hand", "Indicative PTS value", "Recommended review"].forEach((label) => {
        const cell = document.createElement("th");
        cell.scope = "col";
        cell.textContent = label;
        headerRow.appendChild(cell);
      });
      header.appendChild(headerRow);
      table.appendChild(header);

      const body = document.createElement("tbody");
      data.items.forEach((item) => {
        const allocation = item.allocation.status;
        const row = document.createElement("tr");

        const position = document.createElement("td");
        position.dataset.label = "Position";
        addText(position, "strong", "allocation-position", `${item.cnf_city} · ${item.cnf_code}`);
        addText(position, "span", "allocation-sku", item.sku_code);
        row.appendChild(position);

        const statusCell = document.createElement("td");
        statusCell.dataset.label = "Status";
        addBadge(statusCell, allocation);
        row.appendChild(statusCell);

        const cover = document.createElement("td");
        cover.dataset.label = "Stock cover";
        addText(cover, "strong", "", item.months_cover === null ? "Not available" : `${numberFormat.format(item.months_cover)} months`);
        addText(cover, "span", "allocation-subtext", `${numberFormat.format(item.avg_monthly_outward_packs)} packs out / month`);
        row.appendChild(cover);

        const quantity = document.createElement("td");
        quantity.dataset.label = "Stock on hand";
        quantity.textContent = `${numberFormat.format(item.quantity_packs)} packs`;
        row.appendChild(quantity);

        const value = document.createElement("td");
        value.dataset.label = "Indicative PTS value";
        value.className = "allocation-value";
        value.textContent = moneyFormat.format(item.value_inr);
        row.appendChild(value);

        const review = document.createElement("td");
        review.dataset.label = "Recommended review";
        const action = allocation === "SHORTAGE"
          ? "Review replenishment"
          : allocation === "EXCESS"
            ? "Review hold or CDC return"
            : "Check source data";
        addText(review, "strong", "", action);
        addText(review, "span", "allocation-subtext", item.allocation.rule);
        row.appendChild(review);
        body.appendChild(row);
      });
      table.appendChild(body);
      wrapper.appendChild(table);
      list.appendChild(wrapper);
    }
    addText(list, "p", "review-owner", `Decision owners: ${data.human_action_owner}. Recommendations require human approval; no stock is moved automatically.`);
    updatePagination("allocation", data);
    document.getElementById("allocation-out").hidden = false;
    status.textContent = "";
  } catch (err) {
    status.textContent = `Something went wrong: ${err.message}`;
  }
});
