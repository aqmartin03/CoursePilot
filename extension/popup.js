const status = document.querySelector("#status");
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
                        status.textContent = error.message;
                    });
                });

                item.appendChild(toggleButton);
                assignmentList.appendChild(item);
            });
            applyFilter();
        })
        .catch(error => {
            status.textContent = error.message;
        });
}
loadAssignments();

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
        status.textContent = error.message;
    });

const assignmentForm = document.querySelector("#assignment-form");

assignmentForm.addEventListener("submit", function (event) {
    event.preventDefault();

    const assignment = {
        title: document.querySelector("#assignment-title").value,
        due_date: document.querySelector("#assignment-due-date").value,
        course_id: Number(document.querySelector("#course-id").value),
        estimated_hours: Number(document.querySelector("#estimated-hours").value),
        importance: Number(document.querySelector("#importance").value)
    };

    fetch("http://127.0.0.1:5000/api/assignments", {
        method: "POST",
        headers: {
            "Content-Type": "application/json"
        },
        body: JSON.stringify(assignment)
    })
    .then(response => {
        if (!response.ok) {
            throw new Error("Could not create assignment.");
        }
        return response.json();
    })
    .then(() => {
        status.textContent = "Assignment created!";
        assignmentForm.reset();
        loadAssignments();
    })
    .catch(error => {
        status.textContent = error.message;
    });
});