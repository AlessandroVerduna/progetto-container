async function caricaTicket() {
    const contenitore = document.getElementById("lista_ticket");

    const risposta = await fetch("/api/tickets");
    const ticket = await risposta.json();

    if (ticket.length === 0) {
        contenitore.innerHTML = "<p>Nessun ticket ricevuto.</p>";
        return;
    }

    contenitore.innerHTML = ticket.map(t => `
        <div class="ticket ${t.stato}">
            <p><strong>ID:</strong> ${t.id}</p>
            <p><strong>Stato:</strong> ${t.stato}</p>
            <p><strong>Testo:</strong> ${t.testo}</p>
            ${t.risposta_testo
                ? `<p><strong>Risposta:</strong> ${t.risposta_testo}</p>`
                : `
                    <textarea id="risposta_${t.id}" placeholder="Scrivi una risposta..."></textarea>
                    <button onclick="rispondi('${t.id}')">Rispondi</button>
                  `}
        </div>
    `).join("");
}

async function rispondi(id_ticket) {
    const testo = document.getElementById(`risposta_${id_ticket}`).value.trim();
    if (!testo) return;

    const risposta = await fetch(`/api/tickets/${id_ticket}/rispondi`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ testo }),
    });

    if (risposta.ok) {
        caricaTicket();
    } else {
        alert("Errore nell'invio della risposta.");
    }
}

// Carico i ticket appena la pagina si apre
caricaTicket();
