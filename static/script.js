
async function loadMarketData() {

    const tableBody = document.getElementById("market-data");
    const status = document.getElementById("status");
    const total = document.getElementById("total");
    const button = document.getElementById("refresh-button");

    status.textContent = "Fetching market data...";
    button.disabled = true;

    try {

        const response = await fetch("/api/gainers");

        if (!response.ok) {
            throw new Error(`HTTP Error: ${response.status}`);
        }

        const result = await response.json();

        tableBody.replaceChildren();

        result.data.forEach(stock => {

            const row = document.createElement("tr");

            const values = [
                stock.security_code,
                stock.company_name,
                stock.ltp,
                stock.percentage_change + "%"
            ];

            values.forEach(value => {
                const cell = document.createElement("td");
                cell.textContent = value;
                row.appendChild(cell);
            });

            tableBody.appendChild(row);

        });

        total.textContent = result.total;
        status.textContent = "Data fetched successfully.";

    } catch (error) {

        status.textContent = "Error: " + error.message;

    } finally {

        button.disabled = false;

    }
}

document.getElementById("refresh-button")
    .addEventListener("click", loadMarketData);

document.addEventListener("DOMContentLoaded", loadMarketData);
