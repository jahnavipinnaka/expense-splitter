document.addEventListener("DOMContentLoaded", () => {
    console.log("Expense Splitter Core Active");

    const splitTypeSelect = document.getElementById("splitType");
    const amountInput = document.getElementById("amountInput");
    const newMemberInput = document.getElementById("newMemberInput");
    const memberSelect = document.getElementById("memberSelect");
    const splitContainer = document.getElementById("splitContainer");
    const splitInputsList = document.getElementById("splitInputsList");
    const splitStatus = document.getElementById("splitStatus");
    const hiddenSplitField = document.getElementById("hiddenSplitField");
    const submitBtn = document.getElementById("submitBtn");

    if (!splitTypeSelect) return; // Exit if elements not present

    // Global variable loaded in HTML template containing existing members
    const existingMembers = window.APP_MEMBERS || [];

    function getActiveMembers() {
        const members = new Set();
        
        // Add currently selected dropdown member if present
        if (memberSelect && memberSelect.value) {
            members.add(memberSelect.value.trim());
        }
        
        // Add new member if input contains text
        if (newMemberInput && newMemberInput.value.trim()) {
            members.add(newMemberInput.value.trim());
        }

        // Add all other existing members so user can split among everyone
        existingMembers.forEach(m => {
            if (m.trim()) members.add(m.trim());
        });

        return Array.from(members);
    }

    function renderSplitFields() {
        const members = getActiveMembers();
        splitInputsList.innerHTML = "";

        if (members.length === 0) {
            splitInputsList.innerHTML = `<div class="text-muted p-2">Add a member or select a group to display split inputs.</div>`;
            return;
        }

        members.forEach(member => {
            const row = document.createElement("div");
            row.className = "row g-2 align-items-center split-member-row mb-2";
            row.innerHTML = `
                <div class="col-6 col-md-8 text-truncate">
                    <strong>${member}</strong>
                </div>
                <div class="col-6 col-md-4">
                    <div class="input-group input-group-sm">
                        <span class="input-group-text bg-transparent text-secondary border-0">₹</span>
                        <input type="number" step="0.01" min="0" class="form-control split-member-val" data-member="${member}" placeholder="0.00">
                    </div>
                </div>
            `;
            splitInputsList.appendChild(row);
        });

        // Add event listeners to newly generated fields
        const valueInputs = splitInputsList.querySelectorAll(".split-member-val");
        valueInputs.forEach(input => {
            input.addEventListener("input", validateSplits);
        });

        validateSplits();
    }

    function validateSplits() {
        if (splitTypeSelect.value === "equal") {
            splitStatus.classList.add("d-none");
            submitBtn.disabled = false;
            hiddenSplitField.value = "";
            return;
        }

        const totalAmount = parseFloat(amountInput.value) || 0;
        const valueInputs = splitInputsList.querySelectorAll(".split-member-val");
        
        let currentSum = 0;
        const splitParts = [];

        valueInputs.forEach(input => {
            const member = input.getAttribute("data-member");
            const val = parseFloat(input.value) || 0;
            if (val > 0) {
                currentSum += val;
                splitParts.push(`${member}:${val}`);
            }
        });

        splitStatus.classList.remove("d-none");
        
        const remaining = totalAmount - currentSum;
        const formattedSum = currentSum.toFixed(2);
        const formattedTotal = totalAmount.toFixed(2);

        if (Math.abs(remaining) < 0.02) {
            splitStatus.innerHTML = `<i class="bi bi-check-circle-fill me-1"></i> Perfect Split: Sum matches Total (₹${formattedSum})`;
            splitStatus.className = "alert alert-success p-2 mt-2 mb-0 d-flex align-items-center";
            submitBtn.disabled = false;
            hiddenSplitField.value = splitParts.join(",");
        } else {
            const diffText = remaining > 0 
                ? `Short by ₹${remaining.toFixed(2)}` 
                : `Over by ₹${Math.abs(remaining).toFixed(2)}`;
            splitStatus.innerHTML = `<i class="bi bi-exclamation-triangle-fill me-1"></i> Sum is ₹${formattedSum} / ₹${formattedTotal} (${diffText})`;
            splitStatus.className = "alert alert-danger p-2 mt-2 mb-0 d-flex align-items-center";
            submitBtn.disabled = true;
            hiddenSplitField.value = "";
        }
    }

    // Event Listeners
    splitTypeSelect.addEventListener("change", () => {
        if (splitTypeSelect.value === "unequal") {
            splitContainer.classList.remove("d-none");
            renderSplitFields();
        } else {
            splitContainer.classList.add("d-none");
            validateSplits();
        }
    });

    amountInput.addEventListener("input", validateSplits);
    if (newMemberInput) newMemberInput.addEventListener("input", () => {
        if (splitTypeSelect.value === "unequal") renderSplitFields();
    });
    if (memberSelect) memberSelect.addEventListener("change", () => {
        if (splitTypeSelect.value === "unequal") renderSplitFields();
    });
});