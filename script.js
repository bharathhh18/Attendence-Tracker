const API_URL = "https://attendence-tracker-ct4j.onrender.com";
const REQUIRED_PERCENT = 75;

// ================= AUTHENTICATION =================

const token = localStorage.getItem("access_token");

if (!token) {
  window.location.href = "auth.html";
}

// Display logged-in user's name
const welcomeUser = document.getElementById("welcomeUser");

if (welcomeUser) {
  const userName = localStorage.getItem("user_name");
  welcomeUser.textContent = userName
    ? "Welcome, " + userName
    : "Welcome!";
}

// Logout
const logoutBtn = document.getElementById("logoutBtn");

if (logoutBtn) {
  logoutBtn.addEventListener("click", function () {
    localStorage.removeItem("access_token");
    localStorage.removeItem("user_name");

    window.location.href = "auth.html";
  });
}

// ================= API COMMUNICATION =================

async function apiRequest(path, options = {}) {
  const response = await fetch(API_URL + path, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      Authorization: "Bearer " + token,
      ...options.headers,
    },
  });

  // Handle invalid or expired token
  if (response.status === 401 || response.status === 403) {
    localStorage.removeItem("access_token");
    localStorage.removeItem("user_name");

    window.location.href = "auth.html";

    throw new Error("Session expired. Please login again.");
  }

  const data = await response.json();

  if (!response.ok) {
    let message = "Something went wrong.";

    if (typeof data.detail === "string") {
      message = data.detail;
    } else if (Array.isArray(data.detail)) {
      message = data.detail.map(function (item) {
        return item.msg;
      }).join(", ");
    }

    throw new Error(message);
  }

  return data;
}

// ================= SUBJECT API METHODS =================

const storage = {
  loadAll: function () {
    return apiRequest("/subjects");
  },

  create: function (subject) {
    return apiRequest("/subjects", {
      method: "POST",
      body: JSON.stringify(subject),
    });
  },

  update: function (id, subject) {
    return apiRequest("/subjects/" + id, {
      method: "PUT",
      body: JSON.stringify(subject),
    });
  },

  remove: function (id) {
    return apiRequest("/subjects/" + id, {
      method: "DELETE",
    });
  },
};

// ================= APP VARIABLES =================

let subjects = [];
let editingId = null;
let deletingId = null;

// HTML elements
const el = {
  addBtn: document.getElementById("addSubjectBtn"),
  grid: document.getElementById("subjectsGrid"),
  emptyState: document.getElementById("emptyState"),
  summarySection: document.getElementById("summarySection"),
  overallPercent: document.getElementById("overallPercent"),
  overallAttended: document.getElementById("overallAttended"),
  overallConducted: document.getElementById("overallConducted"),
  overallProgress: document.getElementById("overallProgress"),
  subjectCount: document.getElementById("subjectCount"),

  modal: document.getElementById("subjectModal"),
  modalTitle: document.getElementById("modalTitle"),
  form: document.getElementById("subjectForm"),

  inputName: document.getElementById("subjectName"),
  inputEstimated: document.getElementById("estimatedClasses"),
  inputConducted: document.getElementById("classesConducted"),
  inputAttended: document.getElementById("classesAttended"),

  cancelBtn: document.getElementById("cancelBtn"),

  confirmModal: document.getElementById("confirmModal"),
  confirmText: document.getElementById("confirmText"),
  confirmCancel: document.getElementById("confirmCancel"),
  confirmDelete: document.getElementById("confirmDelete"),
};

// ================= HELPER FUNCTIONS =================

function formatDate(iso) {
  if (!iso) return "—";

  const d = new Date(iso);

  return d.toLocaleDateString(undefined, {
    year: "numeric",
    month: "short",
    day: "numeric",
  });
}

function getStatus(percent) {
  if (percent >= 75) {
    return {
      key: "safe",
      label: "Safe",
      icon: "🟢",
    };
  }

  if (percent >= 60) {
    return {
      key: "warning",
      label: "Warning",
      icon: "🟡",
    };
  }

  return {
    key: "danger",
    label: "Critical",
    icon: "🔴",
  };
}

function calcPercent(attended, conducted) {
  if (!conducted || conducted <= 0) return 0;

  return (attended / conducted) * 100;
}

function classesToReachTarget(attended, conducted) {
  const percent = calcPercent(attended, conducted);

  if (percent >= REQUIRED_PERCENT) return 0;

  const needed = Math.ceil(
    (0.75 * conducted - attended) / 0.25
  );

  return Math.max(0, needed);
}

function classesCanSkip(attended, conducted) {
  const percent = calcPercent(attended, conducted);

  if (percent < REQUIRED_PERCENT) return 0;

  return Math.max(
    0,
    Math.floor((attended - 0.75 * conducted) / 0.75)
  );
}

// ================= RENDER FUNCTIONS =================

function render() {
  renderSummary();
  renderSubjects();
}

function renderSummary() {
  if (subjects.length === 0) {
    el.summarySection.classList.add("hidden");
    el.emptyState.classList.remove("hidden");
    return;
  }

  el.emptyState.classList.add("hidden");
  el.summarySection.classList.remove("hidden");

  const totalAttended = subjects.reduce(function (sum, s) {
    return sum + s.attended;
  }, 0);

  const totalConducted = subjects.reduce(function (sum, s) {
    return sum + s.conducted;
  }, 0);

  const percent = calcPercent(totalAttended, totalConducted);
  const status = getStatus(percent);

  el.overallPercent.textContent = percent.toFixed(1) + "%";
  el.overallAttended.textContent = totalAttended;
  el.overallConducted.textContent = totalConducted;
  el.subjectCount.textContent = subjects.length;

  el.overallProgress.style.width =
    Math.min(percent, 100) + "%";

  el.overallProgress.className =
    "progress-fill " + status.key;
}

function renderSubjects() {
  el.grid.innerHTML = "";

  subjects.forEach(function (s) {
    const percent = calcPercent(s.attended, s.conducted);
    const status = getStatus(percent);

    let hintText;

    if (status.key === "safe") {
      const canSkip = classesCanSkip(s.attended, s.conducted);

      hintText =
        "You can skip " + canSkip +
        " class" + (canSkip === 1 ? "" : "es") +
        " and stay ≥ 75%.";
    } else {
      const need = classesToReachTarget(
        s.attended,
        s.conducted
      );

      hintText =
        "Attend the next " + need +
        " class" + (need === 1 ? "" : "es") +
        " to reach 75%.";
    }

    const card = document.createElement("article");
    card.className = "subject-card";

    card.innerHTML =
      '<div class="subject-card-header">' +
        '<div>' +
          '<div class="subject-name"></div>' +
          '<span class="badge ' + status.key + '">' +
            status.icon + " " + status.label +
          '</span>' +
        '</div>' +

        '<div class="subject-actions">' +
          '<button class="btn-icon" data-action="edit">Edit</button>' +
          '<button class="btn-icon" data-action="delete">Delete</button>' +
        '</div>' +
      '</div>' +

      '<div class="subject-percent ' + status.key + '">' +
        percent.toFixed(1) + "%" +
      '</div>' +

      '<div class="progress-bar">' +
        '<div class="progress-fill ' + status.key +
        '" style="width:' + Math.min(percent, 100) + '%"></div>' +
      '</div>' +

      '<div class="subject-meta">' +
        '<span>Attended: <strong>' + s.attended +
        '</strong> of <strong>' + s.conducted +
        '</strong> conducted</span>' +

        '<span>Conducted: ' + s.conducted +
        ' of ' + s.estimated + ' estimated classes</span>' +

        '<span>Last updated: ' + formatDate(s.updatedAt) +
        '</span>' +
      '</div>' +

      '<div class="subject-hint ' + status.key + '">' +
        hintText +
      '</div>';

    card.querySelector(".subject-name").textContent = s.name;

    card.querySelector('[data-action="edit"]')
      .addEventListener("click", function () {
        openEditModal(s.id);
      });

    card.querySelector('[data-action="delete"]')
      .addEventListener("click", function () {
        askDelete(s.id);
      });

    el.grid.appendChild(card);
  });
}

// ================= ADD SUBJECT =================

function openAddModal() {
  editingId = null;

  el.modalTitle.textContent = "Add Subject";
  el.form.reset();

  clearErrors();

  el.modal.classList.remove("hidden");
  el.inputName.focus();
}

// ================= EDIT SUBJECT =================

function openEditModal(id) {
  const s = subjects.find(function (x) {
    return x.id === id;
  });

  if (!s) return;

  editingId = id;

  el.modalTitle.textContent = "Edit Subject";

  el.inputName.value = s.name;
  el.inputEstimated.value = s.estimated;
  el.inputConducted.value = s.conducted;
  el.inputAttended.value = s.attended;

  clearErrors();

  el.modal.classList.remove("hidden");
}

function closeModal() {
  el.modal.classList.add("hidden");
  editingId = null;
}

// ================= FORM VALIDATION =================

function clearErrors() {
  [
    "err-name",
    "err-estimated",
    "err-conducted",
    "err-attended",
  ].forEach(function (id) {
    document.getElementById(id).textContent = "";
  });
}

function validateForm() {
  clearErrors();

  const name = el.inputName.value.trim();
  const estimated = Number(el.inputEstimated.value);
  const conducted = Number(el.inputConducted.value);
  const attended = Number(el.inputAttended.value);

  let ok = true;

  if (!name) {
    document.getElementById("err-name").textContent =
      "Please enter a subject name.";

    ok = false;
  }

  if (!Number.isFinite(estimated) || estimated < 1) {
    document.getElementById("err-estimated").textContent =
      "Enter a positive number.";

    ok = false;
  }

  if (!Number.isFinite(conducted) || conducted < 0) {
    document.getElementById("err-conducted").textContent =
      "Enter zero or a positive number.";

    ok = false;
  }

  if (!Number.isFinite(attended) || attended < 0) {
    document.getElementById("err-attended").textContent =
      "Enter zero or a positive number.";

    ok = false;
  }

  if (ok && conducted > estimated) {
    document.getElementById("err-conducted").textContent =
      "Conducted cannot be greater than estimated monthly classes.";

    ok = false;
  }

  if (ok && attended > conducted) {
    document.getElementById("err-attended").textContent =
      "Attended cannot be greater than conducted classes.";

    ok = false;
  }

  if (!ok) {
    return { ok: false };
  }

  return {
    ok: true,
    data: {
      name: name,
      estimated: estimated,
      conducted: conducted,
      attended: attended,
    },
  };
}

// ================= SAVE SUBJECT =================

async function handleSubmit(event) {
  event.preventDefault();

  const result = validateForm();

  if (!result.ok) return;

  const subjectData = result.data;

  try {
    if (editingId !== null) {
      const response = await storage.update(
        editingId,
        subjectData
      );

      subjects = subjects.map(function (s) {
        return s.id === editingId ? response.subject : s;
      });
    } else {
      const response = await storage.create(subjectData);

      subjects.push(response.subject);
    }

    closeModal();
    render();

  } catch (error) {
    document.getElementById("err-name").textContent =
      error.message;
  }
}

// ================= DELETE SUBJECT =================

function askDelete(id) {
  const s = subjects.find(function (x) {
    return x.id === id;
  });

  if (!s) return;

  deletingId = id;

  el.confirmText.textContent =
    'This will permanently remove "' + s.name +
    '" and its attendance data.';

  el.confirmModal.classList.remove("hidden");
}

function closeConfirm() {
  el.confirmModal.classList.add("hidden");
  deletingId = null;
}

async function confirmDelete() {
  if (deletingId === null) return;

  try {
    await storage.remove(deletingId);

    subjects = subjects.filter(function (s) {
      return s.id !== deletingId;
    });

    closeConfirm();
    render();

  } catch (error) {
    el.confirmText.textContent = error.message;
  }
}

// ================= EVENT LISTENERS =================

el.addBtn.addEventListener("click", openAddModal);
el.cancelBtn.addEventListener("click", closeModal);
el.form.addEventListener("submit", handleSubmit);
el.confirmCancel.addEventListener("click", closeConfirm);
el.confirmDelete.addEventListener("click", confirmDelete);

el.modal.addEventListener("click", function (e) {
  if (e.target === el.modal) {
    closeModal();
  }
});

el.confirmModal.addEventListener("click", function (e) {
  if (e.target === el.confirmModal) {
    closeConfirm();
  }
});

document.addEventListener("keydown", function (e) {
  if (e.key !== "Escape") return;

  if (!el.modal.classList.contains("hidden")) {
    closeModal();
  }

  if (!el.confirmModal.classList.contains("hidden")) {
    closeConfirm();
  }
});

// ================= INITIALIZE APP =================

async function initialize() {
  if (!token) return;

  try {
    subjects = await storage.loadAll();
    render();

  } catch (error) {
    console.error("Could not load subjects:", error);

    if (!localStorage.getItem("access_token")) return;

    alert(
      "Could not connect to the backend. Make sure FastAPI is running."
    );
  }
}

initialize();