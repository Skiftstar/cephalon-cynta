import { createRouter, createWebHistory } from "vue-router";

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    {
      path: "/",
      redirect: "/arsenal",
    },
    {
      path: "/arsenal",
      name: "Arsenal",
      component: () => import("../views/InventoryView.vue"),
    },
    {
      path: "/invasions",
      name: "Invasions",
      component: () => import("../views/InvasionsView.vue"),
    },
  ],
});

export default router;
