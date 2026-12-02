const status = document.querySelector("#status");
const syncStatus = document.querySelector("#sync-status");
const errorMessage = document.querySelector("#error-message");
// showError displays the error message for the user to see
function showError(message) {
    errorMessage.textContent = message;
    errorMessage.style.display = "block";
}
// clearError removes the old errors that were found
function clearError() {
    errorMessage.textContent = "";
    errorMessage.style.display = "none";
}

const assignmentList = document.querySelector("#assignment-list");
let selectedFilter = "all";

const filterButtons = document.querySelectorAll("#assignment-filters button");
filterButtons.forEach(button => {
    button.addEventListener("click", function () {
        selectedFilter = button.dataset.filter;
        applyFilter();
    });
});

function applyFilter() {
    const assignmentItems = assignmentList.querySelectorAll("li");
    assignmentItems.forEach(item => {
        const isCompleted = item.dataset.completed === "true";
        const shouldShow = 
            selectedFilter === "all" ||
            (selectedFilter === "completed" && isCompleted) ||
            (selectedFilter === "incomplete" && !isCompleted);
        
        item.hidden = !shouldShow;
    })
}

function loadAssignments() {
    clearError();
    assignmentList.innerHTML = "";

    fetch("http://127.0.0.1:5000/api/assignments")
        .then(response => {
            if (!response.ok) {
                throw new Error("Could not load assignments.");
            }

            return response.json();
        })
        .then(assignments => {
            status.textContent = 
                `${assignments.length} assignment(s) found.`;

            assignments.forEach(assignment => {
                const item = document.createElement("li");
                item.dataset.completed = assignment.completed;
                const priorityText = assignment.completed
                    ? "Completed"
                    : `Priority #${assignment.priority_rank}`;

                item.textContent =
                    `${assignment.title} | ` +
                    `${assignment.course_code} | ` +
                    `Due: ${assignment.due_date} | ` +
                    `Estimated hours: ${assignment.estimated_hours} | ` +
                    `Importance: ${assignment.importance} | ` +
                    `${priorityText}`;
                
                const statusIndicator = document.createElement("span");
                statusIndicator.textContent = assignment.completed
                    ? " ✓"
                    : " ✗";
                statusIndicator.className = assignment.completed
                    ? "completed"
                    : "incomplete";
                
                item.appendChild(statusIndicator);
                const toggleButton = document.createElement("button");
                toggleButton.textContent = assignment.completed
                    ? "Mark Incomplete"
                    : "Mark Complete";
                toggleButton.addEventListener("click", function () {
                    fetch(
                        `http://127.0.0.1:5000/api/assignments/${assignment.assignment_id}/toggle`,
                        {
                            method: "POST"
                        }
                    )
                    .then(response => {
                        if (!response.ok) {
                            throw new Error(
                                "Could not update assignment."
                            );
                        }
                        return response.json();
                    })
                    .then(() => {
                        loadAssignments();
                    })
                    .catch(error => {
                        showError(error.message);
                    });
                });

                item.appendChild(toggleButton);
                const editButton = document.createElement("button");
                editButton.textContent = "Edit";

                editButton.addEventListener("click", function () {
                    document.querySelector("#assignment-title").value = assignment.title;
                    document.querySelector("#assignment-due-date").value = assignment.due_date;
                    document.querySelector("#course-id").value = assignment.course_id;
                    document.querySelector("#estimated-hours").value = assignment.estimated_hours;
                    document.querySelector("#importance").value = assignment.importance;

                    const assignmentForm = document.querySelector("#assignment-form");
                    assignmentForm.dataset.editingId = assignment.assignment_id;
                    assignmentForm.querySelector("button").textContent = "Save Changes";
                });
                item.appendChild(editButton);

                assignmentList.appendChild(item);
            });
            applyFilter();
        })
        .catch(error => {
            showError(error.message);
        });
}
loadAssignments();

const syncButton = document.querySelector("#sync-button");

syncButton.addEventListener("click", function () {
    clearError();
    syncButton.disabled = true;
    syncButton.textContent = "Syncing...";

    const semesterId = semesterSelect.value;

    if (!semesterId) {
        showError("Please select a semester.");
        return;
    }

    fetch(`http://127.0.0.1:5000/api/canvas/import-sample/${semesterId}`,
        {
            method: "POST"
        }
    )
    .then(response => {
        if (!response.ok) {
            throw new Error("Could not sync sample Canvas data.");
        }
        return response.json();
    })
    .then(data => {
        const semesterName = semesterSelect.options[semesterSelect.selectedIndex].text;
        syncStatus.textContent =
            `${data.courses_imported} courses and ` +
            `${data.assignments_imported} assignments imported into ` +
            `${semesterName}.`;

        loadAssignments();
    })
    .catch(error => {
        showError(error.message);
    })
    .finally(() => {
        syncButton.disabled = false;
        syncButton.textContent = "Sync Sample Canvas";
    });
})

const semesterSelect = document.querySelector("#semester-id");

fetch("http://127.0.0.1:5000/api/semesters")
    .then(response => {
        if (!response.ok) {
            throw new Error("Could not load semesters.");
        }
        return response.json();
    })
    .then(semesters => {
        semesterSelect.innerHTML = "";

        semesters.forEach(semester => {
            const option = document.createElement("option");
            option.value = semester.semester_id;
            option.textContent = semester.name;
            semesterSelect.appendChild(option);
        });
    })
    .catch(error => {
        showError(error.message);
    });

const courseSelect = document.querySelector("#course-id");

fetch("http://127.0.0.1:5000/api/courses")
    .then(response => {
        if (!response.ok) {
            throw new Error("Could not load courses.");
        }
        return response.json();
    })
    .then(courses => {
        courseSelect.innerHTML = "";
        courses.forEach(course => {
            const option = document.createElement("option");

            option.value = course.course_id;
            option.textContent = course.course_code;

            courseSelect.appendChild(option);
        });
    })
    .catch(error => {
        showError(error.message);
    });

const assignmentForm = document.querySelector("#assignment-form");

assignmentForm.addEventListener("submit", function (event) {
    clearError();
    event.preventDefault();

    const assignment = {
        title: document.querySelector("#assignment-title").value,
        due_date: document.querySelector("#assignment-due-date").value,
        course_id: Number(document.querySelector("#course-id").value),
        estimated_hours: Number(document.querySelector("#estimated-hours").value),
        importance: Number(document.querySelector("#importance").value)
    };

    const editingId = assignmentForm.dataset.editingId;
    const url = editingId
        ? `http://127.0.0.1:5000/api/assignments/${editingId}`
        : "http://127.0.0.1:5000/api/assignments";

    const method = editingId ? "PATCH" : "POST";

    fetch(url, {
        method: method,
        headers: {
            "Content-Type": "application/json"
        },
        body: JSON.stringify(assignment)
    })
    .then(response => {
        if (!response.ok) {
            throw new Error("Could not save assignment.");
        }
        return response.json();
    })
    .then(() => {
        assignmentForm.reset();
        delete assignmentForm.dataset.editingId;

        assignmentForm.querySelector("button").textContent = "Add Assignment";
        loadAssignments();
    })
    .catch(error => {
        showError(error.message);
    });
});