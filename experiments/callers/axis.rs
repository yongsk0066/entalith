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
