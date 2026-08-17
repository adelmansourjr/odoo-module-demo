import { registry } from "@web/core/registry";
import { stepUtils } from "@web_tour/tour_utils";

registry.category("web_tour.tours").add("operations_request_hub_ui_tour", {
    url: "/odoo",
    steps: () => [
        ...stepUtils.goToAppSteps("operations_request_hub.operations_request_menu_root"),
        {
            content: "Open the operational reporting menu",
            trigger: '[data-menu-xmlid="operations_request_hub.operations_request_menu_reports"]',
            run: "click",
        },
        {
            content: "Open request analysis",
            trigger: '[data-menu-xmlid="operations_request_hub.operations_request_menu_report_analysis"]',
            run: "click",
        },
        {
            content: "Confirm request analysis loads",
            trigger: ".o_pivot_view, .o_graph_view, .o_list_view",
        },
        {
            content: "Confirm report search is available",
            trigger: "input[placeholder=\"Search...\"]",
        },
    ],
});
