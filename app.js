const API_URL = "http://127.0.0.1:8000";
let currentUser = null;

function getToken() {
    return localStorage.getItem("kc_access_token");
}

function getAuthHeaders() {
    const token = getToken();
    const headers = { "Content-Type": "application/json" };
    if (token) {
        headers["Authorization"] = "Bearer " + token;
    }
    return headers;
}

function sendNavigationLog(eventType, toTarget) {
    const fromPage = window.location.pathname.split("/").pop() || "index.html";
    const payload = JSON.stringify({
        event_type: eventType,
        from_page: fromPage,
        to_target: toTarget
    });

    if (navigator.sendBeacon) {
        const blob = new Blob([payload], { type: "application/json" });
        navigator.sendBeacon(API_URL + "/logs/navigation", blob);
    } else {
        fetch(API_URL + "/logs/navigation", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: payload,
            keepalive: true
        }).catch(() => {});
    }
}

async function initAuthState() {
    const navLink = document.getElementById("nav-cabinet-link");
    const cabinetBadge = document.getElementById("cabinet-user-badge");
    const logoutBtn = document.getElementById("logout-btn");
    const token = getToken();

    if (!token) {
        toggleAdminUI(false);
        return;
    }

    try {
        const res = await fetch(API_URL + "/auth/me", { headers: getAuthHeaders() });
        if (!res.ok) {
            localStorage.removeItem("kc_access_token");
            toggleAdminUI(false);
            return;
        }
        const data = await res.json();
        currentUser = data.user;

        if (navLink) {
            navLink.textContent = currentUser.username + " (" + currentUser.role.toUpperCase() + ")";
        }
        if (cabinetBadge) {
            cabinetBadge.textContent = "Аккаунт: " + currentUser.username + " | Роль: " + currentUser.role.toUpperCase();
        }
        if (logoutBtn) {
            logoutBtn.classList.remove("hidden");
        }

        const isAdmin = currentUser.role === "admin";
        toggleAdminUI(isAdmin);

        const myTicketsSection = document.getElementById("my-tickets-section");
        if (myTicketsSection) {
            myTicketsSection.classList.remove("hidden");
            await loadMyTickets();
        }

        if (isAdmin && document.getElementById("admin-section")) {
            await loadAdminPanel();
        }
    } catch (err) {
        console.error("Ошибка проверки сессии:", err);
    }
}

function toggleAdminUI(isAdmin) {
    document.querySelectorAll(".admin-only").forEach(el => {
        el.classList.toggle("hidden", !isAdmin);
    });
}

async function loginUser() {
    const username = document.getElementById("auth-username").value.trim();
    const password = document.getElementById("auth-password").value;
    if (!username || !password) return alert("Введите логин и пароль!");

    const res = await fetch(API_URL + "/auth/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ username, password })
    });
    const data = await res.json();
    if (!res.ok) return alert(data.detail || "Ошибка входа");

    localStorage.setItem("kc_access_token", data.token);
    location.reload();
}

async function registerUser() {
    const username = document.getElementById("auth-username").value.trim();
    const full_name = document.getElementById("auth-fullname").value.trim();
    const password = document.getElementById("auth-password").value;
    if (!username || !full_name || !password) return alert("Для регистрации заполните логин, ФИО и пароль!");

    const res = await fetch(API_URL + "/auth/register", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ username, full_name, password })
    });
    const data = await res.json();
    if (!res.ok) return alert(data.detail || "Ошибка регистрации");

    localStorage.setItem("kc_access_token", data.token);
    location.reload();
    if (password.length < 8) {
    return alert("Пароль должен содержать минимум 8 символов!");
}
}

function logoutUser() {
    localStorage.removeItem("kc_access_token");
    currentUser = null;
    location.reload();
}

async function loadFleetFromDB() {
    const fleetGrid = document.getElementById("fleet-grid");
    if (!fleetGrid) return;

    try {
        const res = await fetch(API_URL + "/fleet");
        const data = await res.json();
        fleetGrid.innerHTML = "";

        if (!data.fleet || data.fleet.length === 0) {
            fleetGrid.innerHTML = `<p style="text-align:center; grid-column: 1 / -1; color: #64748B;">В таблице fleet пока нет записей</p>`;
            return;
        }

        data.fleet.forEach(item => {
            const card = document.createElement("div");
            card.className = "aircraft-card";
            card.innerHTML = `
                <div class="aircraft-image">
                    <span class="availability">${item.badge}</span>
                    <img src="${item.image_path}" alt="${item.model}">
                </div>
                <h3>${item.model}</h3>
                <div class="pax-capacity">
                    <span class="pax-label">${item.pax_capacity}</span>
                </div>
                <div class="aircraft-details">
                    <p><strong>Range:</strong> ${item.flight_range}</p>
                    <p><strong>Key Route:</strong> ${item.key_route}</p>
                    <p><strong>Engines:</strong> ${item.engines}</p>
                </div>
            `;
            fleetGrid.appendChild(card);
        });
    } catch (err) {
        fleetGrid.innerHTML = `<p style="text-align:center; grid-column: 1 / -1; color: #DC2626;">Ошибка подключения к FastAPI (127.0.0.1:8000)</p>`;
    }
}

function buildFilterQueryString() {
    const params = new URLSearchParams();
    const idEl = document.getElementById("filter-id");
    if (!idEl) return "";

    const flightId = idEl.value.trim();
    const search = document.getElementById("filter-search").value.trim();
    const status = document.getElementById("filter-status").value;
    const flightDate = document.getElementById("filter-date").value;
    const minPax = document.getElementById("filter-min-pax").value.trim();
    const maxPax = document.getElementById("filter-max-pax").value.trim();
    const sortBy = document.getElementById("sort-by").value;

    if (flightId) params.append("flight_id", flightId);
    if (search) params.append("search", search);
    if (status) params.append("status", status);
    if (flightDate) params.append("flight_date", flightDate);
    if (minPax !== "") params.append("min_pax", minPax);
    if (maxPax !== "") params.append("max_pax", maxPax);
    if (sortBy) params.append("sort_by", sortBy);

    const qs = params.toString();
    return qs ? "?" + qs : "";
}

async function loadFlights() {
    const tbody = document.getElementById("flights-body");
    const buySelect = document.getElementById("buy-flight-select");
    if (!tbody && !buySelect) return;

    const statusEl = document.getElementById("sync-status");
    try {
        const queryString = buildFilterQueryString();
        const res = await fetch(API_URL + "/flights" + queryString);
        const data = await res.json();

        if (document.getElementById("stat-total")) {
            document.getElementById("stat-total").textContent = data.total_flights;
            document.getElementById("stat-passengers").textContent = Number(data.total_passengers).toLocaleString("ru-RU");
            document.getElementById("stat-delayed").textContent = data.delayed_count;
            document.getElementById("stat-load").textContent = data.average_load + "%";
        }
        if (statusEl && statusEl.textContent.startsWith("Нет связи")) {
            statusEl.textContent = "Подключено к FastAPI";
        }

        if (buySelect) {
            buySelect.innerHTML = "";
            (data.flights || []).forEach(f => {
                const opt = document.createElement("option");
                opt.value = f.id;
                opt.textContent = `${f.flight_code} | ${f.route} | ${f.departure_time} (${f.status})`;
                buySelect.appendChild(opt);
            });
        }

        if (!tbody) return;
        tbody.innerHTML = "";
        if (!data.flights || data.flights.length === 0) {
            tbody.innerHTML = `<tr><td colspan="8" style="text-align:center; padding: 24px; color: #64748B;">По выбранным фильтрам в PostgreSQL рейсов не найдено</td></tr>`;
            return;
        }

        const isAdmin = currentUser && currentUser.role === "admin";
        data.flights.forEach(f => {
            const badgeClass = f.status.replace(" ", "-");
            const tr = document.createElement("tr");
            const adminCell = isAdmin ? `
                <td>
                    <select class="status-select" onchange="updateStatus(${f.id}, this.value)">
                        <option value="">Статус...</option>
                        <option value="On Time">On Time</option>
                        <option value="Scheduled">Scheduled</option>
                        <option value="Boarding">Boarding</option>
                        <option value="In Flight">In Flight</option>
                        <option value="Delayed">Delayed</option>
                        <option value="Landed">Landed</option>
                        <option value="Cancelled">Cancelled</option>
                    </select>
                    <button type="button" class="occ-btn danger" onclick="deleteFlight(${f.id})">Удалить</button>
                </td>
            ` : "";

            tr.innerHTML = `
                <td><strong>#${f.id}</strong></td>
                <td><strong>${f.flight_code}</strong></td>
                <td>${f.aircraft}</td>
                <td>${f.route}</td>
                <td><strong>${f.departure_time}</strong></td>
                <td>${f.passengers} чел.</td>
                <td><span class="badge ${badgeClass}">${f.status}</span></td>
                ${adminCell}
            `;
            tbody.appendChild(tr);
        });
    } catch (err) {
        if (statusEl) {
            statusEl.textContent = "Нет связи с FastAPI (127.0.0.1:8000)";
        }
    }
}

function resetAllFilters() {
    document.getElementById("filter-id").value = "";
    document.getElementById("filter-search").value = "";
    document.getElementById("filter-status").value = "";
    document.getElementById("filter-date").value = "";
    document.getElementById("filter-min-pax").value = "";
    document.getElementById("filter-max-pax").value = "";
    document.getElementById("sort-by").value = "time_asc";
    loadFlights();
}

async function downloadBackendCSV() {
    const statusEl = document.getElementById("sync-status");
    const queryString = buildFilterQueryString();
    sendNavigationLog("EXPORT_CSV", "/flights/export" + queryString);
    try {
        const res = await fetch(API_URL + "/flights/export" + queryString);
        if (!res.ok) {
            if (statusEl) statusEl.textContent = "Ошибка выгрузки CSV";
            return;
        }
        const csvBlob = await res.blob();
        const url = window.URL.createObjectURL(csvBlob);
        const link = document.createElement("a");
        link.href = url;
        link.download = "air_astana_schedule.csv";
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
        window.URL.revokeObjectURL(url);
        if (statusEl) statusEl.textContent = "CSV-отчёт скачан";
    } catch (err) {
        if (statusEl) statusEl.textContent = "Сервер FastAPI не запущен";
    }
}

async function syncAviationstack() {
    const statusEl = document.getElementById("sync-status");
    statusEl.textContent = "Запрос к Aviationstack...";
    try {
        const res = await fetch(API_URL + "/flights/sync", {
            method: "POST",
            headers: getAuthHeaders()
        });
        const info = await res.json();
        if (res.ok) {
            statusEl.textContent = "Загружено рейсов: " + (info.synced_count || info.synced || 0);
            loadFlights();
        } else {
            statusEl.textContent = "Ошибка: " + (info.detail || "неизвестно");
        }
    } catch (err) {
        statusEl.textContent = "Сервер FastAPI не запущен";
    }
}

async function addFlight() {
    const statusEl = document.getElementById("sync-status");
    const rawDt = document.getElementById("in-datetime").value;
    const formattedDt = rawDt ? rawDt.replace("T", " ") : "2026-12-14 15:30";

    const payload = {
        flight_code: document.getElementById("in-code").value.trim() || "KC101",
        aircraft: document.getElementById("in-aircraft").value.trim() || "Airbus A321neo",
        route: document.getElementById("in-route").value.trim() || "NQZ - ALA",
        departure_time: formattedDt,
        passengers: Number(document.getElementById("in-passengers").value || 165),
        status: document.getElementById("in-status").value
    };

    try {
        const res = await fetch(API_URL + "/flights", {
            method: "POST",
            headers: getAuthHeaders(),
            body: JSON.stringify(payload)
        });
        const data = await res.json();
        if (res.ok) {
            if (statusEl) statusEl.textContent = "Рейс " + payload.flight_code + " сохранён";
            loadFlights();
        } else {
            alert(data.detail || "Требуются права администратора");
        }
    } catch (err) {
        if (statusEl) statusEl.textContent = "Ошибка сохранения рейса";
    }
}

async function updateStatus(id, newStatus) {
    if (!newStatus) return;
    const res = await fetch(API_URL + `/flights/${id}/status`, {
        method: "PUT",
        headers: getAuthHeaders(),
        body: JSON.stringify({ status: newStatus })
    });
    if (!res.ok) {
        const data = await res.json();
        alert(data.detail || "Ошибка смены статуса");
    }
    loadFlights();
}

async function deleteFlight(id) {
    const res = await fetch(API_URL + `/flights/${id}`, {
        method: "DELETE",
        headers: getAuthHeaders()
    });
    if (!res.ok) {
        const data = await res.json();
        alert(data.detail || "Ошибка удаления");
    }
    loadFlights();
}

async function buyTicket() {
    if (!currentUser) {
        alert("Для покупки билета войдите в систему или зарегистрируйтесь!");
        return;
    }
    const payload = {
        flight_id: Number(document.getElementById("buy-flight-select").value),
        passenger_name: document.getElementById("buy-pax-name").value.trim(),
        seat_number: document.getElementById("buy-seat").value.trim(),
        ticket_class: document.getElementById("buy-class").value
    };
    if (!payload.passenger_name || !payload.seat_number) {
        return alert("Укажите ФИО пассажира и номер места!");
    }

    const res = await fetch(API_URL + "/tickets/buy", {
        method: "POST",
        headers: getAuthHeaders(),
        body: JSON.stringify(payload)
    });
    const data = await res.json();
    if (!res.ok) return alert(data.detail || "Ошибка покупки билета");

    const r = data.receipt;
    document.getElementById("buy-receipt-output").innerHTML = `
        <div class="ticket-receipt">
            <strong>ПОСАДОЧНЫЙ ЧЕК AIR ASTANA</strong><br>
            Код брони (PNR): <strong>${r.booking_code}</strong><br>
            Пассажир: ${r.passenger_name}<br>
            Рейс: <strong>${r.flight_code}</strong> (${r.route}) | Борт: ${r.aircraft}<br>
            Вылет: ${r.departure_time} | Место: <strong>${r.seat_number}</strong> (${r.ticket_class})<br>
            Оплачено: <strong>${Number(r.price_kzt).toLocaleString("ru-RU")} ₸</strong>
        </div>
    `;
    await loadMyTickets();
    await loadFlights();
    if (currentUser.role === "admin") await loadAdminPanel();
}

async function checkTicketByCode() {
    const code = document.getElementById("check-pnr-input").value.trim();
    const out = document.getElementById("check-pnr-output");
    if (!code) return;

    const res = await fetch(API_URL + "/tickets/check/" + encodeURIComponent(code));
    const data = await res.json();
    if (!res.ok) {
        out.innerHTML = `<p style="color:#DC2626; font-weight:600; margin-top:10px;">${data.detail}</p>`;
        return;
    }

    const t = data.ticket;
    out.innerHTML = `
        <div class="ticket-receipt">
            <strong>БИЛЕТ ПОДТВЕРЖДЁН (${t.booking_code})</strong><br>
            Пассажир: <strong>${t.passenger_name}</strong><br>
            Рейс: <strong>${t.flight_code}</strong> — ${t.route}<br>
            Воздушное судно: ${t.aircraft}<br>
            Вылет: ${t.departure_time}<br>
            Статус рейса: <strong>${t.flight_status}</strong> | Место: ${t.seat_number} (${t.ticket_class})
        </div>
    `;
}

async function loadMyTickets() {
    const tbody = document.getElementById("my-tickets-body");
    if (!tbody) return;

    const res = await fetch(API_URL + "/tickets/my", { headers: getAuthHeaders() });
    if (!res.ok) return;
    const data = await res.json();

    tbody.innerHTML = "";
    if (!data.tickets || data.tickets.length === 0) {
        tbody.innerHTML = `<tr><td colspan="6" style="text-align:center; color:#64748B;">У вас пока нет оформленных билетов.</td></tr>`;
        return;
    }

    data.tickets.forEach(t => {
        tbody.innerHTML += `
            <tr>
                <td><strong>${t.booking_code}</strong></td>
                <td>${t.flight_code}</td>
                <td>${t.route}</td>
                <td>${t.departure_time}</td>
                <td>${t.seat_number} (${t.ticket_class})</td>
                <td><strong>${t.flight_status}</strong></td>
            </tr>
        `;
    });
}

async function loadAdminPanel() {
    const usersBody = document.getElementById("admin-users-body");
    const ticketsBody = document.getElementById("admin-tickets-body");

    if (usersBody) {
        const uRes = await fetch(API_URL + "/admin/users", { headers: getAuthHeaders() });
        if (uRes.ok) {
            const uData = await uRes.json();
            usersBody.innerHTML = "";
            uData.users.forEach(u => {
                const nextRole = u.role === "admin" ? "passenger" : "admin";
                usersBody.innerHTML += `
                    <tr>
                        <td>#${u.id}</td>
                        <td><strong>${u.username}</strong></td>
                        <td>${u.full_name}</td>
                        <td><span class="role-tag ${u.role}">${u.role.toUpperCase()}</span></td>
                        <td><button type="button" class="occ-btn" style="padding:5px 10px; font-size:12px;" onclick="adminChangeRole(${u.id}, '${nextRole}')">Сделать ${nextRole}</button></td>
                    </tr>
                `;
            });
        }
    }

    if (ticketsBody) {
        const tRes = await fetch(API_URL + "/admin/tickets", { headers: getAuthHeaders() });
        if (tRes.ok) {
            const tData = await tRes.json();
            ticketsBody.innerHTML = "";
            tData.tickets.forEach(t => {
                ticketsBody.innerHTML += `
                    <tr>
                        <td><strong>${t.booking_code}</strong></td>
                        <td>${t.passenger_name}</td>
                        <td>${t.username}</td>
                        <td>${t.flight_code}</td>
                        <td>${t.route}</td>
                        <td>${Number(t.price_kzt).toLocaleString("ru-RU")} ₸</td>
                    </tr>
                `;
            });
        }
    }
}

async function adminChangeRole(userId, role) {
    const res = await fetch(API_URL + `/admin/users/${userId}/role`, {
        method: "PUT",
        headers: getAuthHeaders(),
        body: JSON.stringify({ role })
    });
    if (res.ok) {
        await loadAdminPanel();
    } else {
        const data = await res.json();
        alert(data.detail || "Ошибка смены роли");
    }
}

document.addEventListener("DOMContentLoaded", async () => {
    const currentPage = window.location.pathname.split("/").pop() || "index.html";
    sendNavigationLog("PAGE_OPEN", currentPage);

    document.addEventListener("click", (e) => {
        const link = e.target.closest("a");
        if (!link) return;
        const href = link.getAttribute("href") || "";
        if (!href || href.startsWith("#")) return;

        const isExternal = href.startsWith("http://") || href.startsWith("https://");
        sendNavigationLog(isExternal ? "EXTERNAL_EXIT" : "INTERNAL_NAV", href);
    });

    window.addEventListener("beforeunload", () => {
        sendNavigationLog("PAGE_LEAVE", currentPage);
    });

    await initAuthState();
    await loadFleetFromDB();
    await loadFlights();
});

async function updateFlightPriceAndSeats() {
    const select = document.getElementById("buy-flight-select");
    const classSelect = document.getElementById("buy-class");
    const hint = document.getElementById("occupied-seats-hint");
    if (!select || !select.value) return;

    const text = (select.options[select.selectedIndex].textContent || "").toUpperCase();
    let economyPrice = 38000;
    if (text.includes("LHR") || text.includes("FRA") || text.includes("JFK") || text.includes("NRT")) {
        economyPrice = 185000;
    } else if (text.includes("DXB") || text.includes("IST") || text.includes("BKK") || text.includes("HKT")) {
        economyPrice = 115000;
    }
    const businessPrice = Math.round(economyPrice * 2.5);

    if (classSelect) {
        classSelect.options[0].textContent = "Economy — " + economyPrice.toLocaleString("ru-RU") + " ₸";
        classSelect.options[1].textContent = "Business — " + businessPrice.toLocaleString("ru-RU") + " ₸";
    }

    if (hint) {
        try {
            const res = await fetch(API_URL + "/tickets/occupied/" + select.value);
            if (res.ok) {
                const data = await res.json();
                hint.textContent = data.occupied_seats.length
                    ? "Уже занятые места: " + data.occupied_seats.join(", ")
                    : "Все места пока свободны";
            }
        } catch (err) {
            hint.textContent = "";
        }
    }
}