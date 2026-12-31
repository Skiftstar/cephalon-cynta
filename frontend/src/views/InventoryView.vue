<script setup lang="ts">
import Drawer from "@/components/General/Drawer.vue";
import ItemDetailsDrawer from "@/components/InventoryList/Drawer/ItemDetailsDrawer.vue";
import InventoryHeader from "@/components/InventoryList/InventoryHeader/InventoryHeader.vue";
import InventoryList from "@/components/InventoryList/InventoryList.vue";
import type { BuildTags, Item } from "@/types/Inventory";
import { getVariantOf } from "@/util/itemUtil";
import { computed, provide, ref, watch } from "vue";

const props = defineProps<{
  inv: Item[];
}>();

const getFiltersFromStorage = (): {
  status: string[];
  category: string;
  variant: string;
  wishlist: string;
  build: string;
  sort: string;
} => {
  try {
    const statusFilter = JSON.parse(
      localStorage.getItem("activeFilters") ?? '["done"]',
    );
    const categoryFilter = JSON.parse(
      localStorage.getItem("categoryFilter") ?? '"all"',
    );
    const variantFilter = JSON.parse(
      localStorage.getItem("variantFilter") ?? '"all"',
    );
    const wishlistFilter = JSON.parse(
      localStorage.getItem("wishlistFilter") ?? '"all"',
    );
    const buildFilter = JSON.parse(
      localStorage.getItem("buildFilter") ?? '"all"',
    );
    const sortFilter = JSON.parse(
      localStorage.getItem("sortFilter") ?? '"name"',
    );
    return {
      status: statusFilter,
      category: categoryFilter,
      variant: variantFilter,
      wishlist: wishlistFilter,
      build: buildFilter,
      sort: sortFilter,
    };
  } catch {
    return {
      status: ["done"],
      category: "all",
      variant: "all",
      wishlist: "all",
      build: "all",
      sort: "name",
    };
  }
};
const statusFilters = ["done", "unfinished", "not_owned", "unknown"];

const storedFilters = getFiltersFromStorage();

const activeFilters = ref<string[]>(storedFilters.status);
const categoryFilter = ref<string>(storedFilters.category);
const variantFilter = ref<string>(storedFilters.variant);
const wishlistFilter = ref<string>(storedFilters.wishlist);
const buildFilter = ref<string>(storedFilters.build);
const sortFilter = ref<string>(storedFilters.sort);

const searchQuery = ref<string>("");

watch(activeFilters, (value) => {
  localStorage.setItem("activeFilters", JSON.stringify(value));
});
watch(categoryFilter, (value) => {
  localStorage.setItem("categoryFilter", JSON.stringify(value));
});
watch(variantFilter, (value) => {
  localStorage.setItem("variantFilter", JSON.stringify(value));
});
watch(wishlistFilter, (value) => {
  localStorage.setItem("wishlistFilter", JSON.stringify(value));
});
watch(buildFilter, (value) => {
  localStorage.setItem("buildFilter", JSON.stringify(value));
});
watch(sortFilter, (value) => {
  localStorage.setItem("sortFilter", JSON.stringify(value));
});

// Done items always count as not wishlisted
const wishlistSortValue = (item: Item) =>
  item.inv.wishlist && item.inv.status !== "done" ? item.inv.priority : -1;

const filteredInv = computed(() =>
  props.inv
    .filter(
      (i) =>
        activeFilters.value.includes(i.inv.status) &&
        i.name.toLowerCase().includes(searchQuery.value.toLowerCase()) &&
        (categoryFilter.value === "all" ||
          i.category == categoryFilter.value) &&
        (variantFilter.value === "all" ||
          getVariantOf(i) === variantFilter.value) &&
        (wishlistFilter.value === "all" ||
          (wishlistFilter.value === "wishlist" && i.inv.wishlist === true) ||
          i.inv.priority >= Number(wishlistFilter.value)) &&
        (buildFilter.value === "all" ||
          (buildFilter.value === "planned" && i.inv.planned === true) ||
          i.inv.builds.find(
            (b) => b.tags[buildFilter.value as keyof BuildTags] === true,
          )),
    )
    .sort(
      (a, b) =>
        (sortFilter.value == "wishlist" &&
          wishlistSortValue(b) - wishlistSortValue(a)) ||
        (sortFilter.value != "name" &&
          statusFilters.indexOf(a.inv.status) -
            statusFilters.indexOf(b.inv.status)) ||
        a.name.localeCompare(b.name),
    ),
);

const showDrawer = ref(false);
const selectedItem = ref<Item | null>(null);

const selectItem = (item: Item) => {
  selectedItem.value = item;
  showDrawer.value = true;
};
provide("selectItem", selectItem);
</script>

<template>
  <ItemDetailsDrawer :item="selectedItem" :inv="inv" v-model="showDrawer" />
  <InventoryHeader
    :possible-filters="statusFilters"
    :total-item-count="inv.length"
    :filtered-item-count="filteredInv.length"
    v-model:active-filters="activeFilters"
    v-model:searchQuery="searchQuery"
    v-model:category-filter="categoryFilter"
    v-model:variant-filter="variantFilter"
    v-model:wishlist-filter="wishlistFilter"
    v-model:build-filter="buildFilter"
    v-model:sort-filter="sortFilter"
  />
  <InventoryList
    :active-status-filters="activeFilters"
    :search-query="searchQuery"
    :inv="filteredInv"
    @select="selectItem"
  />
</template>
