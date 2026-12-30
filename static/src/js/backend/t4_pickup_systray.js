/** @odoo-module **/

import { browser } from "@web/core/browser/browser";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";

import { Component, onMounted, onWillUnmount, useState } from "@odoo/owl";

const POLL_MS = 30000;

/**
 * Aviso de retiros en tienda pendientes. El servidor responde False a quien no
 * es del equipo de tienda: en ese caso no se muestra nada ni se vuelve a consultar.
 */
export class T4PickupSystray extends Component {
    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.state = useState({ count: 0 });
        this.timer = null;
        onMounted(() => {
            this.timer = browser.setInterval(() => this.refresh(), POLL_MS);
            this.refresh();
        });
        onWillUnmount(() => this.stopPolling());
    }

    get title() {
        return `Retiros en tienda pendientes: ${this.state.count}`;
    }

    stopPolling() {
        browser.clearInterval(this.timer);
    }

    async refresh() {
        let count;
        try {
            // "silent": la consulta periódica no muestra el indicador de carga.
            count = await this.orm.silent.call("sale.order", "t4_pickup_pending_count", []);
        } catch {
            // Falla pasajera de red o servidor: se reintenta en la próxima vuelta.
            return;
        }
        if (count === false) {
            this.stopPolling();
        }
        this.state.count = count || 0;
    }

    openPending() {
        this.action.doAction("web_taller4.action_t4_pickup_pending", { clearBreadcrumbs: true });
    }
}
T4PickupSystray.template = "web_taller4.PickupSystray";

registry
    .category("systray")
    .add("web_taller4.pickup_alert", { Component: T4PickupSystray }, { sequence: 90 });
