/** @odoo-module **/

import { browser } from "@web/core/browser/browser";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";

import { Component, onMounted, onWillUnmount, useState } from "@odoo/owl";

const POLL_MS = 30000;

/**
 * Aviso de pedidos web pendientes. El servidor responde False a quien no es miembro
 * ni responsable de un equipo de ventas con el aviso: en ese caso no se muestra nada
 * ni se vuelve a consultar.
 */
export class T4OrderSystray extends Component {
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
        return `Pedidos web pendientes: ${this.state.count}`;
    }

    stopPolling() {
        browser.clearInterval(this.timer);
    }

    async refresh() {
        let count;
        try {
            // "silent": la consulta periódica no muestra el indicador de carga.
            count = await this.orm.silent.call("sale.order", "t4_pending_order_count", []);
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
        this.action.doAction("web_taller4.action_t4_orders_pending", { clearBreadcrumbs: true });
    }
}
T4OrderSystray.template = "web_taller4.OrderSystray";

registry
    .category("systray")
    .add("web_taller4.order_alert", { Component: T4OrderSystray }, { sequence: 90 });
