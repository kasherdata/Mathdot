# Anthropic formal-math r7 — determinant-normalized skin blend (REJECT)
Pin anthropics/formal-math6bb031d7ecd6f25331359cd20e5d4333f389da9b.12 distinct selected files642 lines,80/6480. Haar/Cone L22–37 A/det(A)^(1/n) applied to neutral cylinder twist LBS. Ordinary LBS, determinant normalized LBS, ordinary normalized quaternion blend (pure rotation coincident pivot, equivalent pure-rotation DQS), exact slerp reference. Seven angles15/45/90/135/170/179/180°,17 weights k/16,32 circumference×5 axial points2720 per angle,16px/unit. LBS max radius/volume deficit at90° det.5; normalization det1 but unwanted4.16px axial stretch. Calculated RMS px LBS/normalized/quaternion:15 .09697/.05632/.000801;45 .86236/.52573/.02179;90 3.312/2.397/.17848;135 6.959/7.034/.62755;170 10.256/18.622/1.31119;179 11.126/64.418/1.55187;180 11.223/17.923/1.58053 (normalized refuses160 at det<1e−12).179 max361.70px, axial361.48. A=1−w+w cosθ,B=w sinθ,M=[[A,−B,0],[B,A,0],[0,0,1]],det=A²+B², M/cbrt(det); normalized quaternion angle2atan2(w sin(θ/2),1−w+wcos(θ/2)); slerp wθ. Points cos/sin(2πj/32),z=(i−2)/2. Determinant not global skin volume; ordinary quaternion wins. Hypothetical px displacement, no actual render or native rig, no proof verification.
Paths relative lattices/proof/QL/Analysis:
Calculus/Line.lean c8dc22bb5e071ecbdb18635acd83872b42d27f8a L23–26
Haar/Cone.lean 9195908273f7722e1b2a22c1e6fc64b5738a17da L22–48,76–90
Haar/Lebesgue.lean e1010a3dce9297a49fc2fc3e6602ed02d6c5c6e8 L39–49
Haar/SL.lean 0da71525d3c5ffc1536afcc7f46db942264dddba L40–44
Measure/CompactGroup.lean d69b854a9b940770939f1c30b41ae3b622fc7e7d L34–46
Measure/Count.lean b443955420d05b1049002aa428a668907c2c798a L19–27
Measure/Euclidean.lean 58feb6045b6d118afa6140cca1d9fc21c3f85d1a L25–31
Measure/Integrable.lean 24e13df5babd9f12965afce5a88c360477d250f4 L41–57,71–75
Measure/Pi.lean 194e3ef43e4eca1ee00d68e4f38e523564cc59e4 L19–29
Metric/Semicontinuous.lean 3a23447ef6b72bc8a78212501ee3e5b68addbaba L20–32
Metric/Supremum.lean d00e982ac0629a86df731ad3427251902574c538 L25–33
Operator/Definite.lean 4768d58e0f6ea23866dca8537fb93788b379200e L25–34,53–66
