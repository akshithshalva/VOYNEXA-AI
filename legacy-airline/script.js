const domesticFlights = [
    { num: 1001, route: "Hyderabad to Mumbai", charge: 4500 },
    { num: 1002, route: "Hyderabad to Delhi", charge: 4800 },
    { num: 1003, route: "Hyderabad to Chennai", charge: 4200 }
  ];
  
  const internationalFlights = [
    { num: 2001, route: "Hyderabad to Dubai", charge: 25000 },
    { num: 2002, route: "Hyderabad to London", charge: 60000 },
    { num: 2003, route: "Hyderabad to New York", charge: 75000 }
  ];
  
  function showPage(id) {
    document.querySelectorAll('.page').forEach(p => p.classList.remove('active'));
    document.getElementById(id).classList.add('active');
}
  
  function login() {
    const username = document.getElementById('username').value;
    const password = document.getElementById('password').value;
    const error = document.getElementById('loginError');

    if (username === "admin" && password === "1234") {
        showPage("mainMenu");
    } else {
        error.textContent = "Invalid username or password!";
    }
}
  
  function populateFlightOptions() {
    const domesticSelect = document.getElementById("domesticFlightSelect");
    const internationalSelect = document.getElementById("internationalFlightSelect");

    domesticFlights.forEach(f => {
        const opt = document.createElement("option");
        opt.value = f.num;
        opt.textContent = `${f.num} - ${f.route} (Rs.${f.charge})`;
        domesticSelect.appendChild(opt);
    });

    internationalFlights.forEach(f => {
        const opt = document.createElement("option");
        opt.value = f.num;
        opt.textContent = `${f.num} - ${f.route} (Rs.${f.charge})`;
        internationalSelect.appendChild(opt);
    });
}
  
  function confirmTicket(type) {
    const name = document.getElementById(`${type}Name`).value;
    const id = document.getElementById(`${type}Id`).value;
    const flightNum = document.getElementById(`${type}FlightSelect`).value;
    const flightData = type === 'domestic' ? domesticFlights : internationalFlights;
    const selectedFlight = flightData.find(f => f.num == flightNum);

    if (!name || !id) {
        alert("Please fill all fields.");
        return;
    }

    const ticketHTML = `
        <p><strong>Name:</strong> ${name}</p>
        <p><strong>ID:</strong> ${id}</p>
        <p><strong>Flight Number:</strong> ${selectedFlight.num}</p>
        <p><strong>Route:</strong> ${selectedFlight.route}</p>
        <p><strong>Charge:</strong> Rs.${selectedFlight.charge}</p>
    `;

    document.getElementById("ticketInfo").innerHTML = ticketHTML;
    showPage("ticketPage");
}
  
  function exitSystem() {
    alert("Thanks for using IndiGo Airlines. Goodbye!");
    location.reload();
  }
  
  function displayFlights() {
    const list = document.getElementById("flightList");
    list.innerHTML = "<h3>Domestic Flights</h3>" + domesticFlights.map(f => 
        `<p>${f.num} - ${f.route} - Rs.${f.charge}</p>`).join('') +
        "<h3>International Flights</h3>" + internationalFlights.map(f => 
        `<p>${f.num} - ${f.route} - Rs.${f.charge}</p>`).join('');
}
  
  window.onload = () => {
    populateFlightOptions();
    displayFlights();
  };