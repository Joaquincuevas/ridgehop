//! Repeater search kernels matching `src/ridgehop/repeater.py`.

/// Fraction of 8 compass rays around each grid cell whose valid samples stay at or below the cell's elevation.
///
/// Mirrors `repeater._grid_visibility(z_grid, reach)` in `src/ridgehop/repeater.py`.
/// `z_grid` is a row-major `height * width` slice; `f64::NAN` marks masked / missing cells.
/// A ray only counts as clear if at least one step `1..=reach` along it hits a valid (non-NaN) cell
/// and every valid sample along that ray is `<=` the source cell's elevation.
pub fn grid_visibility(z_grid: &[f64], height: usize, width: usize, reach: usize) -> Vec<f64> {
    let _ = (z_grid, height, width, reach);
    todo!("implement repeater::grid_visibility matching repeater._grid_visibility")
}

/// Best bottleneck path `src -> dst` for each edge count `1..=max_edges`.
///
/// Mirrors `repeater._widest_path(weights, src, dst, max_edges)` in `src/ridgehop/repeater.py`.
/// `weights` is a row-major `n * n` slice where `weights[u * n + v]` is the margin of hop `u -> v`
/// (`f64::NAN` means no usable hop). Returns one entry per edge count `1..=max_edges`:
/// `Some((weakest_margin, path_nodes))` or `None` when `dst` cannot be reached in exactly that
/// many edges without revisiting a node (and without continuing past `dst`).
pub fn widest_path(
    weights: &[f64],
    n: usize,
    src: usize,
    dst: usize,
    max_edges: usize,
) -> Vec<Option<(f64, Vec<usize>)>> {
    let _ = (weights, n, src, dst, max_edges);
    todo!("implement repeater::widest_path matching repeater._widest_path")
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::test_support::{assert_approx, load_vectors, parse_nullable_f64_slice};

    #[test]
    #[ignore = "not implemented yet"]
    fn grid_visibility_matches_vectors() {
        let data = load_vectors("grid_visibility");
        let tol = data["tolerance"].as_f64().unwrap();
        for case in data["cases"].as_array().unwrap() {
            let name = case["name"].as_str().unwrap();
            let height = case["height"].as_u64().unwrap() as usize;
            let width = case["width"].as_u64().unwrap() as usize;
            let reach = case["reach"].as_u64().unwrap() as usize;
            let z_grid = parse_nullable_f64_slice(&case["z_grid"]);
            let expected: Vec<f64> = case["expected"]
                .as_array()
                .unwrap()
                .iter()
                .map(|v| v.as_f64().unwrap())
                .collect();
            let got = grid_visibility(&z_grid, height, width, reach);
            assert_eq!(got.len(), expected.len(), "{name}: length mismatch");
            for (i, (&g, &e)) in got.iter().zip(expected.iter()).enumerate() {
                assert_approx(g, e, tol, &format!("{name}[{i}]"));
            }
        }
    }

    #[test]
    #[ignore = "not implemented yet"]
    fn widest_path_matches_vectors() {
        let data = load_vectors("widest_path");
        let tol = data["tolerance"].as_f64().unwrap();
        for case in data["cases"].as_array().unwrap() {
            let name = case["name"].as_str().unwrap();
            let n = case["n"].as_u64().unwrap() as usize;
            let src = case["src"].as_u64().unwrap() as usize;
            let dst = case["dst"].as_u64().unwrap() as usize;
            let max_edges = case["max_edges"].as_u64().unwrap() as usize;
            let weights = parse_nullable_f64_slice(&case["weights"]);
            let expected = case["expected"].as_array().unwrap();
            let got = widest_path(&weights, n, src, dst, max_edges);
            assert_eq!(got.len(), expected.len(), "{name}: length mismatch");
            for (step, (g, e)) in got.iter().zip(expected.iter()).enumerate() {
                if e.is_null() {
                    assert!(g.is_none(), "{name}[{step}]: expected None");
                } else {
                    let (got_margin, got_path) = g
                        .as_ref()
                        .unwrap_or_else(|| panic!("{name}[{step}]: expected Some"));
                    let exp_margin = e["margin_db"].as_f64().unwrap();
                    assert_approx(
                        *got_margin,
                        exp_margin,
                        tol,
                        &format!("{name}[{step}].margin"),
                    );
                    // Multiple simple paths can share the same bottleneck edge; verify path validity.
                    assert_eq!(
                        got_path.len(),
                        step + 2,
                        "{name}[{step}]: expected {} nodes",
                        step + 2
                    );
                    assert_eq!(got_path[0], src, "{name}[{step}]: must start at src");
                    assert_eq!(
                        *got_path.last().unwrap(),
                        dst,
                        "{name}[{step}]: must end at dst"
                    );
                    let mut seen = vec![false; n];
                    let mut min_edge = f64::INFINITY;
                    for (idx, &node) in got_path.iter().enumerate() {
                        assert!(!seen[node], "{name}[{step}]: revisited node {node}");
                        seen[node] = true;
                        if idx > 0 {
                            let prev = got_path[idx - 1];
                            let w = weights[prev * n + node];
                            assert!(!w.is_nan(), "{name}[{step}]: NaN edge {prev}->{node}");
                            min_edge = min_edge.min(w);
                        }
                    }
                    assert_approx(
                        min_edge,
                        *got_margin,
                        tol,
                        &format!("{name}[{step}].bottleneck"),
                    );
                }
            }
        }
    }
}
