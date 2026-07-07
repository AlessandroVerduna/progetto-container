async function creaTicket() {
    const id_utente = document.getElementById("id_utente").value.trim();
    const testo = document.getElementById("testo_ticket").value.trim();
    const messaggio = document.getElementById("messaggio");

    if (!id_utente || !testo) {
        messaggio.textContent = "Inserisci nome utente e testo del ticket.";
        return;
    }

    const risposta = await fetch("/api/tickets", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ id_utente, testo }),
    });

    if (risposta.ok) {
        messaggio.textContent = "Ticket inviato!";
        document.getElementById("testo_ticket").value = "";
        caricaTicket();
    } else {
        messaggio.textContent = "Errore nell'invio del ticket.";
    }
}

async function caricaTicket() {
    const id_utente = document.getElementById("id_utente").value.trim();
    const contenitore = document.getElementById("lista_ticket");

    if (!id_utente) {
        contenitore.innerHTML = "<p>Inserisci il nome utente per vedere i tuoi ticket.</p>";
        return;
    }

    const risposta = await fetch(`/api/tickets/${id_utente}`);
    const ticket = await risposta.json();

    if (ticket.length === 0) {
        contenitore.innerHTML = "<p>Nessun ticket trovato.</p>";
        return;
    }

    contenitore.innerHTML = ticket.map(t => `
        <div class="ticket ${t.stato}">
            <p><strong>Stato:</strong> ${t.stato}</p>
            <p><strong>Testo:</strong> ${t.testo}</p>
            ${t.risposta_testo ? `<p><strong>Risposta:</strong> ${t.risposta_testo}</p>` : ""}
        </div>
    `).join("");
}
