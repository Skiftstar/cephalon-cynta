import { createRouter, createWebHistory } from "vue-router";

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    {
      path: "/inventory",
      name: "inventory",
      component: () => import("../components/InventoryList/InventoryList.vue"),
    },
  ],
});

export default router;
