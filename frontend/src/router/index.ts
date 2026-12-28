import { createRouter, createWebHistory } from "vue-router";

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    {
      path: "/arsenal",
      name: "Arsenal",
      component: () => import("../views/InventoryView.vue"),
    },
  ],
});

export default router;
