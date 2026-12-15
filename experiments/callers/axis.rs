// Included under cfg(test) in the pinned lattice_transport::optimal_face.
#[test]
fn entalith_axis() {
    use super::graph_tv_cost;
    let (mut cases, mut positives, mut asymmetric, mut omitted, mut threshold) = (0, 0, 0, 0, 0);
    for w in 0i64..=12 {
        for v in 0..=w {
            for d in -3i32..=3 {
                let rows = [(0, 1, 0, w), (0, 1, d, v)];
                let flow = v * i64::from(d.signum());
                let face = AxisFace::checked(&[0, 0], &rows, &[flow, -flow]).unwrap();
                let min = if d == 0 { w + v } else { w - v };
                let excess = |x: i32| graph_tv_cost(&[0, x], &rows) - graph_tv_cost(&[0, 0], &rows);
                for x in -9..=9 {
                    assert_eq!(
                        excess(x),
                        w * i64::from(x.abs()) + v * i64::from((x - d).abs() - d.abs())
                    );
                }
                assert_eq!(min, excess(1).min(excess(-1)));
                for root in 0..2 {
                    for delta in 0..=8 {
                        let full = face.persistent(root, delta, 64, None).unwrap();
                        let limited = face.persistent(root, delta, 0, None).unwrap();
                        let fixed = delta < min;
                        assert!(full[root] && limited[root]);
                        assert_eq!(full[1 - root], fixed);
                        assert!(!limited[1 - root] || fixed);
                        cases += 1;
                        if delta == 5 {
                            positives += i32::from(fixed);
                            asymmetric += i32::from((excess(1) > 5) != (excess(-1) > 5));
                            omitted += i32::from(fixed && !limited[1 - root]);
                            threshold += i32::from(min == 5 || min == 6);
                        }
                    }
                }
            }
        }
    }
    assert_eq!(cases, 11466);
    println!(
        "AXIS {:?}",
        [cases, cases / 9, positives, asymmetric, omitted, threshold]
    );
}

// Exercise the caller that reconstructs signed flow from both slack arrays.
#[test]
fn entalith_pinned() {
    use super::{GraphTvProgress, LatticeTransportState};
    use qristal_hal::{BudgetPolicy, BudgetTracker, FixedClock};

    let points = vec![[0, 0], [1, 0], [0, 1], [1, 1]];
    let xy: Vec<_> = points
        .iter()
        .map(|p| [f64::from(p[0]), f64::from(p[1])])
        .collect();
    let state = LatticeTransportState {
        rough_n: 29,
        pitch_px: 1.,
        tl_center: [0., 0.],
        basis: [1., 0., 0., 1.],
        finder_rings: vec![],
        pts: xy.clone(),
        z_norm: xy,
        local_frames: vec![[1., 0., 0., 1.]; 4],
        component: vec![0; 4],
        tree_addresses: points,
        tree_conflicts: 1,
        edges: vec![
            (0, 1, 1, 0, 8),
            (0, 2, 0, 1, 3),
            (1, 2, -1, 1, 3),
            (0, 3, 1, 1, 6),
            (0, 3, 1, 0, 1),
        ],
    };
    let budget = BudgetTracker::new(&FixedClock(0), BudgetPolicy::realtime_42ms());
    let solution = GraphTvProgress::new(&state, None)
        .advance_canonical(&state, &budget)
        .unwrap();
    let (root, excess, quota) = (0, 5, 64);
    let combined = solution.pinned(&state, root, excess, &budget).unwrap();
    let mut masks = Vec::new();
    for a in 0..2 {
        let face = solution.axis(&state, a, Some(&budget)).unwrap();
        masks.push(face.persistent(root, excess, quota, None).unwrap());
        let arcs: Vec<_> = face
            .edges
            .iter()
            .map(|r| [r.residual, r.weight, r.flow])
            .collect();
        println!("\nARCS {:?}", arcs);
    }
    let rows: Vec<_> = state
        .edges
        .iter()
        .map(|&(a, b, u, v, w)| [a as i64, b as i64, i64::from(u), i64::from(v), w])
        .collect();
    println!(
        "PINNED [{root}, {excess}, {quota}] {:?} {:?} {:?} {:?} {:?} {:?} {:?}",
        rows,
        solution.repair.addresses,
        solution.repair.tight_slack_u,
        solution.repair.tight_slack_v,
        solution.signs,
        masks,
        combined
    );
    assert_eq!(combined, [true, true, true, false]);
    // Holding lengths fixed, a sign change on the last nonzero residual
    // must not be accepted as another certificate of this assignment.
    let mut invalid = solution;
    invalid.signs[4] ^= 2;
    assert!(invalid.pinned(&state, 0, 5, &budget).is_none());
}
