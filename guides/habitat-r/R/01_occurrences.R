# 01_occurrences.R
# Species records from GBIF: download, clean, thin.
# Study area: Hindu Kush, Karakoram, western Himalaya
#   (66-82 E, 30-38.5 N).
# Species: snow leopard (Panthera uncia) and brown bear
#   (Ursus arctos; here the Himalayan U. a. isabellinus).
# Lines are kept under 70 characters so that they fit the
# editor and the book's screenshots without scrolling.

library(rgbif)              # GBIF API client
library(CoordinateCleaner)  # flags georeferencing errors
library(dplyr)              # data manipulation
library(terra)              # rasters, for thinning

bbox <- c(xmin = 66, xmax = 82, ymin = 30, ymax = 38.5)
species <- c(snow_leopard = "Panthera uncia",
             brown_bear   = "Ursus arctos")
dir.create("data/raw", recursive = TRUE, showWarnings = FALSE)
dir.create("data/work", recursive = TRUE, showWarnings = FALSE)

# 1. Download ---------------------------------------------------
get_gbif <- function(name) {
  key <- name_backbone(name)$usageKey
  res <- occ_search(
    taxonKey = key,
    hasCoordinate = TRUE,
    hasGeospatialIssue = FALSE,
    decimalLongitude = "66,82",
    decimalLatitude = "30,38.5",
    limit = 5000
  )
  res$data
}
raw <- lapply(species, get_gbif)

cols <- c("key", "scientificName", "decimalLongitude",
          "decimalLatitude", "year", "basisOfRecord",
          "coordinateUncertaintyInMeters", "countryCode",
          "datasetName", "institutionCode")
for (s in names(raw)) {
  d <- raw[[s]][, intersect(cols, names(raw[[s]]))]
  f <- file.path("data/raw", paste0("gbif_", s, ".csv"))
  write.csv(d, f, row.names = FALSE)
}

# 2. Clean ------------------------------------------------------
# iNaturalist obscures threatened species by about 29 km, so
# records are kept if their uncertainty is at most 30 km.
basis_ok <- c("HUMAN_OBSERVATION", "MACHINE_OBSERVATION",
              "OCCURRENCE", "OBSERVATION",
              "PRESERVED_SPECIMEN", "MATERIAL_SAMPLE")
clean_one <- function(d) {
  n0 <- nrow(d)
  d <- d |>
    rename(unc = coordinateUncertaintyInMeters) |>
    filter(!is.na(decimalLongitude),
           !is.na(decimalLatitude)) |>
    filter(is.na(year) | year >= 1990) |>
    filter(is.na(unc) | unc <= 30000) |>
    filter(basisOfRecord %in% basis_ok)
  n1 <- nrow(d)
  ok <- clean_coordinates(
    d, lon = "decimalLongitude", lat = "decimalLatitude",
    species = "scientificName",
    tests = c("capitals", "centroids", "equal",
              "institutions", "zeros", "duplicates"),
    value = "flagged", verbose = FALSE
  )
  d <- d[ok, ]
  list(data = d,
       steps = c(downloaded = n0, after_filters = n1,
                 after_cleaner = nrow(d)))
}

# 3. Thin -------------------------------------------------------
# Keep one record per 20 km cell, to reduce sampling bias.
thin_grid <- function(d, km = 20) {
  r <- rast(ext(bbox), res = km / 111, crs = "EPSG:4326")
  xy <- as.matrix(d[, c("decimalLongitude",
                        "decimalLatitude")])
  d[!duplicated(cellFromXY(r, xy)), ]
}

rows <- list()
for (s in names(raw)) {
  cl <- clean_one(raw[[s]])
  th <- thin_grid(cl$data)
  f <- file.path("data/work", paste0("occ_", s, "_clean.csv"))
  write.csv(th, f, row.names = FALSE)
  rows[[s]] <- data.frame(species = s, t(cl$steps),
                          after_thinning = nrow(th))
}
tab <- do.call(rbind, rows)
dir.create("outputs/tables", recursive = TRUE,
           showWarnings = FALSE)
write.csv(tab, "outputs/tables/occurrence_cleaning.csv",
          row.names = FALSE)
tab
