"""Độ giống nội dung giữa các item: TF-IDF trên cặp thuộc tính:token rồi lấy cosine."""

from dataclasses import dataclass

import numpy as np
import polars as pl
from numpy.typing import NDArray
from scipy.sparse import csr_matrix, diags_array

# Thư viện có type hint nhưng không kèm py.typed và để hở một tham số kiểu Unknown
from sparse_dot_topn import sp_matmul_topn  # pyright: ignore[reportMissingTypeStubs, reportUnknownVariableType]

IGNORED_PROPERTY = "available"
MIN_ITEMS_PER_FEATURE = 2
MAX_ITEM_SHARE_PER_FEATURE = 0.1
NEIGHBORS_PER_ITEM = 100


@dataclass(frozen=True)
class ContentMatrices:
    """Hàng thứ r của hai ma trận ứng với item_ids[r]."""

    item_ids: NDArray[np.int64]
    tfidf: csr_matrix
    property_values: csr_matrix


@dataclass(frozen=True)
class ContentNeighbors:
    """Mỗi hàng là hàng xóm của một item, giống nhất đứng trước. Ô trống có id = -1."""

    item_ids: NDArray[np.int32]
    similarities: NDArray[np.float32]
    shared_properties: NDArray[np.uint8]


def _binary_matrix(pairs: pl.DataFrame, column: str, item_count: int) -> csr_matrix:
    codes = pairs.select("row", pl.col(column).rank("dense").cast(pl.Int64).sub(1).alias("code")).unique()
    column_count = int(codes["code"].n_unique())
    ones = np.ones(codes.height, dtype=np.float32)
    return csr_matrix((ones, (codes["row"].to_numpy(), codes["code"].to_numpy())), shape=(item_count, column_count))


def build_content_matrices(latest_properties: pl.DataFrame) -> ContentMatrices:
    """latest_properties: mỗi cặp (itemid, property) một dòng, kèm value mới nhất."""
    content = latest_properties.filter(pl.col("property") != IGNORED_PROPERTY)
    item_ids = content["itemid"].unique().sort()
    rows = pl.DataFrame({"itemid": item_ids}).with_row_index("row").with_columns(pl.col("row").cast(pl.Int64))
    content = content.join(rows, on="itemid")
    item_count = len(item_ids)

    tokens = content.select("row", "property", pl.col("value").str.extract_all(r"\S+").alias("token")).explode("token")
    features = tokens.drop_nulls("token").select(
        "row", pl.concat_str("property", "token", separator=":").alias("feature")
    )
    presence = _binary_matrix(features, "feature", item_count)
    items_per_feature = np.asarray(presence.sum(axis=0)).ravel()
    is_kept = (items_per_feature >= MIN_ITEMS_PER_FEATURE) & (
        items_per_feature <= MAX_ITEM_SHARE_PER_FEATURE * item_count
    )
    inverse_frequency = np.log(item_count / items_per_feature[is_kept]) + 1
    weighted = csr_matrix(presence[:, np.flatnonzero(is_kept)] @ diags_array(inverse_frequency))
    row_norms = np.sqrt(np.asarray(weighted.multiply(weighted).sum(axis=1)).ravel())
    scale = np.divide(1.0, row_norms, out=np.zeros_like(row_norms), where=row_norms > 0)
    tfidf = csr_matrix(diags_array(scale) @ weighted, dtype=np.float32)

    # Thuộc tính mà mọi item cùng một giá trị thì không nói lên điểm giống nào
    varying = content.filter(pl.col("value").n_unique().over("property") > 1)
    values = varying.select("row", pl.concat_str("property", "value", separator="=").alias("property_value"))
    return ContentMatrices(item_ids.to_numpy(), tfidf, _binary_matrix(values, "property_value", item_count))


def nearest_items(matrices: ContentMatrices, first_row: int, last_row: int, threads: int) -> ContentNeighbors:
    """Hàng xóm của các item ở hàng [first_row, last_row), không tính chính nó."""
    top = sp_matmul_topn(
        matrices.tfidf[first_row:last_row],
        csr_matrix(matrices.tfidf.T),
        top_n=NEIGHBORS_PER_ITEM + 1,
        threshold=0.0,
        sort=True,
        n_threads=threads,
    )
    query_rows = np.repeat(np.arange(first_row, last_row), np.diff(top.indptr))
    is_other_item = top.indices != query_rows
    query_rows, neighbor_rows, similarities = (
        query_rows[is_other_item],
        top.indices[is_other_item],
        top.data[is_other_item],
    )

    # Thứ hạng của từng hàng xóm trong hàng của nó
    counts = np.bincount(query_rows - first_row, minlength=last_row - first_row)
    ranks = np.arange(len(query_rows)) - np.repeat(np.cumsum(counts) - counts, counts)
    is_kept = ranks < NEIGHBORS_PER_ITEM
    query_rows, neighbor_rows, similarities, ranks = (
        a[is_kept] for a in (query_rows, neighbor_rows, similarities, ranks)
    )

    shared = matrices.property_values[query_rows].multiply(matrices.property_values[neighbor_rows]).sum(axis=1)
    shape = (last_row - first_row, NEIGHBORS_PER_ITEM)
    neighbors = ContentNeighbors(
        np.full(shape, -1, dtype=np.int32), np.zeros(shape, dtype=np.float32), np.zeros(shape, dtype=np.uint8)
    )
    position = (query_rows - first_row, ranks)
    neighbors.item_ids[position] = matrices.item_ids[neighbor_rows]
    neighbors.similarities[position] = similarities
    neighbors.shared_properties[position] = np.minimum(np.asarray(shared).ravel(), 255)
    return neighbors
