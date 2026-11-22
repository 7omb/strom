"""The laws of strom's combinators, as data: a law is two patterns of terms with the types of their variables
(`laws.Law`). `TERM_LAWS` holds the published axioms of the structures that the stages form, and what an
enumeration of small terms found (`docs/decisions/law-tests.md`). `ACCEPTED_LAWS` holds the laws that the
enumeration finds too and that are left out of `TERM_LAWS`, because they follow from it in more steps than the
enumerator takes, or are laws of the fuel, a helper of the tests (`docs/decisions/law-completeness.md`). `LAWS`
holds both.

`stages/test_combinators.py` tests that each one holds: an instance of the law, types for its parameters and a
generated term for each variable, in a drawn context. Such a law is a rewrite as well (`rewriting.rewrites`), by
which the enumerator of small terms tells what the laws explain (`enumeration`)."""

from items import INT
from laws import Law, ListOf, PairOf, StageType, SumOf, TypeExpression, TypeVariable
from rewriting import Var
from terms import MAX_OUTPUTS, Chain, Gather, Lifted, Loop, Mapped, Plumbing, Product, Route, StageKind, Term

_A, _B, _C, _D, _E = (TypeVariable(name) for name in "ABCDE")
_X, _Y = TypeVariable("X"), TypeVariable("Y")
_F, _G, _H, _K, _P = Var("f"), Var("g"), Var("h"), Var("k"), Var("p")
_FEW = 3  # the outputs of a stage that stands with others in a row, or in a loop, which applies its body again


def _stage(source: TypeExpression, target: TypeExpression, few: bool = False, kind: StageKind = "any") -> StageType:
    return StageType(source=source, target=target, max_outputs=_FEW if few else MAX_OUTPUTS, kind=kind)


def _first(inner: Term) -> Term:
    return Lifted("first", inner)


def _second(inner: Term) -> Term:
    return Lifted("second", inner)


def _left(inner: Term) -> Term:
    return Lifted("left", inner)


def _right(inner: Term) -> Term:
    return Lifted("right", inner)


def _row(*parts: Term) -> Term:
    return Chain(parts)


_IDENTITY, _SWAP, _FST, _DUPLICATE = Plumbing("identity"), Plumbing("swap"), Plumbing("fst"), Plumbing("duplicate")
_SND, _TAG_BY_DIGEST = Plumbing("snd"), Plumbing("tag_by_digest")
_FLATTEN, _UNTAG, _SINGLETON = Plumbing("flatten"), Plumbing("untag"), Plumbing("singleton")
_ASSOC_RIGHT, _ASSOC_LEFT, _ASSOC_SUM = Plumbing("assoc_right"), Plumbing("assoc_left"), Plumbing("assoc_sum")
_DIST, _UNDIST, _TO_LEFT, _TO_RIGHT = Plumbing("dist"), Plumbing("undist"), Plumbing("to_left"), Plumbing("to_right")


# The body of a loop is drawn and may feed back without end, so its items carry fuel (`term_stages.spend_fuel`):
# from (A, int) to Either[(A, int), B], and for a loop in a loop to Either[(A, int), Either[(A, int), B]].
def _fuelled(body: Term) -> Term:
    return _row(_first(body), Plumbing("spend_fuel"))


_FUELLED = _fuelled(_F)
_FUELLED_NESTED = _row(_first(_F), Plumbing("spend_fuel_nested"))
_FUELLED_ITEM = PairOf(_A, INT)
_BODY = {"f": _stage(_A, SumOf(_A, _B), few=True)}  # the stage of a fuelled body

CATEGORY_LAWS = [
    Law(
        name="chain_is_associative",
        variables={"f": _stage(_A, _B, few=True), "g": _stage(_B, _C, few=True), "h": _stage(_C, _D, few=True)},
        source=_A,
        lhs=_row(_row(_F, _G), _H),
        rhs=_row(_F, _row(_G, _H)),
        calls="same",
    ),
    Law(
        name="identity_in_front",
        variables={"f": _stage(_A, _B)},
        source=_A,
        lhs=_row(_IDENTITY, _F),
        rhs=_F,
        calls="same",
    ),
    Law(
        name="identity_behind",
        variables={"f": _stage(_A, _B)},
        source=_A,
        lhs=_row(_F, _IDENTITY),
        rhs=_F,
        calls="same",
    ),
]

LIFTING_LAWS = [
    # the two rewrites of `docs/decisions/law-rewrites.md` are `first_of_chain` and `first_is_product_with_identity`
    Law(
        name="first_of_chain",
        variables={"f": _stage(_A, _B, few=True), "g": _stage(_B, _C, few=True)},
        source=PairOf(_A, _X),
        lhs=_row(_first(_F), _first(_G)),
        rhs=_first(_row(_F, _G)),
        calls="same",
    ),
    Law(
        name="second_of_chain",
        variables={"f": _stage(_A, _B, few=True), "g": _stage(_B, _C, few=True)},
        source=PairOf(_X, _A),
        lhs=_row(_second(_F), _second(_G)),
        rhs=_second(_row(_F, _G)),
        calls="same",
    ),
    # runs promise a bag, so lifted stages on different elements can be reordered: the outputs stay the same,
    # the calls do not (`test_reordering_lifted_stages_keeps_the_outputs_not_the_calls`)
    Law(
        name="first_and_second_commute",
        variables={"f": _stage(_A, _B, few=True), "g": _stage(_C, _D, few=True)},
        source=PairOf(_A, _C),
        lhs=_row(_first(_F), _second(_G)),
        rhs=_row(_second(_G), _first(_F)),
        calls="unrelated",
    ),
    Law(
        name="second_is_swapped_first",
        variables={"f": _stage(_A, _B)},
        source=PairOf(_X, _A),
        lhs=_second(_F),
        rhs=_row(_SWAP, _first(_F), _SWAP),
        calls="same",
    ),
]

# `product` as the monoidal product of the category of stages: a bifunctor, symmetric and associative
PRODUCT_LAWS = [
    Law(
        name="product_is_first_then_second",
        variables={"f": _stage(_A, _B, few=True), "g": _stage(_C, _D, few=True)},
        source=PairOf(_A, _C),
        lhs=Product(_F, _G),
        rhs=_row(_first(_F), _second(_G)),
        calls="unrelated",  # a product calls g once per input, the chain once per output of f
    ),
    # lifting, which rewrites every part of f, against a product, which leaves f as it is
    Law(
        name="first_is_product_with_identity",
        variables={"f": _stage(_A, _B)},
        source=PairOf(_A, _X),
        lhs=_first(_F),
        rhs=Product(_F, _IDENTITY),
        calls="same",
    ),
    Law(
        name="second_is_product_with_identity",
        variables={"f": _stage(_A, _B)},
        source=PairOf(_X, _A),
        lhs=_second(_F),
        rhs=Product(_IDENTITY, _F),
        calls="same",
    ),
    Law(
        name="interchange",
        variables={
            "f": _stage(_A, _B, few=True),
            "g": _stage(_C, _D, few=True),
            "h": _stage(_B, _E, few=True),
            "k": _stage(_D, _Y, few=True),
        },
        source=PairOf(_A, _C),
        lhs=_row(Product(_F, _G), Product(_H, _K)),
        rhs=Product(_row(_F, _H), _row(_G, _K)),
        calls="unrelated",  # the left side calls h once per output of g, the right side once
    ),
    Law(
        name="product_is_symmetric",
        variables={"f": _stage(_A, _B, few=True), "g": _stage(_C, _D, few=True)},
        source=PairOf(_A, _C),
        lhs=_row(Product(_F, _G), _SWAP),
        rhs=_row(_SWAP, Product(_G, _F)),
        calls="same",
    ),
    Law(
        name="product_is_associative",
        variables={"f": _stage(_A, _B, few=True), "g": _stage(_C, _D, few=True), "h": _stage(_E, _Y, few=True)},
        source=PairOf(PairOf(_A, _C), _E),
        lhs=Product(Product(_F, _G), _H),
        rhs=_row(_ASSOC_RIGHT, Product(_F, Product(_G, _H)), _ASSOC_LEFT),
        calls="same",
    ),
    Law(
        name="product_of_identities",
        variables={},
        source=PairOf(_A, _C),
        lhs=Product(_IDENTITY, _IDENTITY),
        rhs=_IDENTITY,
        calls="same",
    ),
]

# The laws that hold for some stages only: a stage with at most one output can be copied, one with exactly one
# dropped. A rewrite may use them only there (`docs/decisions/law-rewrites.md`).
COPY_AND_DISCARD_LAWS = [
    Law(
        name="copy_of_at_most_one_output",
        variables={"f": _stage(_A, _B, kind="at most one output")},
        source=_A,
        lhs=_row(_F, _DUPLICATE),
        rhs=_row(_DUPLICATE, Product(_F, _F)),
        calls="no more on the left",  # the product calls f twice
    ),
    Law(
        name="discard_of_exactly_one_output",
        variables={"f": _stage(_A, _B), "g": _stage(_C, _D, kind="exactly one output")},
        source=PairOf(_A, _C),
        lhs=_row(Product(_F, _G), _FST),
        rhs=_row(_FST, _F),
        calls="no more on the right",  # the right side never calls g
    ),
]

# The laws of `product` that change the calls, for stages with at most one output: there one side makes no more
# calls, because it does not call what comes after a stage that gave nothing. So a filter is cheaper in front.
CALL_SAVING_LAWS = [
    Law(
        name="product_of_at_most_one_output_is_first_then_second",
        variables={"f": _stage(_A, _B, kind="at most one output"), "g": _stage(_C, _D, few=True)},
        source=PairOf(_A, _C),
        lhs=Product(_F, _G),
        rhs=_row(_first(_F), _second(_G)),
        calls="no more on the right",  # the chain calls g where f gave an output, the product for every input
    ),
    Law(
        name="interchange_of_at_most_one_output",
        variables={
            "f": _stage(_A, _B, kind="at most one output"),
            "g": _stage(_C, _D, kind="at most one output"),
            "h": _stage(_B, _E, few=True),
            "k": _stage(_D, _Y, few=True),
        },
        source=PairOf(_A, _C),
        lhs=_row(Product(_F, _G), Product(_H, _K)),
        rhs=Product(_row(_F, _H), _row(_G, _K)),
        calls="no more on the left",  # the left side calls h and k where both f and g gave an output
    ),
]

# The arrow laws of `first` (Hughes 2000) that compare lifted with unlifted or singly lifted stages
ARROW_LAWS = [
    Law(  # first f >>> arr fst = arr fst >>> f
        name="first_then_fst",
        variables={"f": _stage(_A, _B)},
        source=PairOf(_A, _X),
        lhs=_row(_first(_F), _FST),
        rhs=_row(_FST, _F),
        calls="same",
    ),
    Law(  # first (first f) >>> arr assoc = arr assoc >>> first f
        name="first_first_then_assoc",
        variables={"f": _stage(_A, _B)},
        source=PairOf(PairOf(_A, _X), _Y),
        lhs=_row(_first(_first(_F)), _ASSOC_RIGHT),
        rhs=_row(_ASSOC_RIGHT, _first(_F)),
        calls="same",
    ),
    Law(  # first (arr f) = arr (first f), for a function in each placement of a leaf
        name="first_of_a_function",
        variables={"p": _stage(_A, _B, kind="function")},
        source=PairOf(_A, _X),
        lhs=_first(_P),
        rhs=Mapped("first", _P),
        calls="same",
    ),
]

# The ArrowChoice laws of `left` (Hughes 2000), the definition of `route` by `left` and `right`, and the
# distributivity that lifting a route uses. The laws of `right` and of the other tag are what the enumeration of
# small terms found (`docs/decisions/law-enumeration.md`): no pure stage mirrors a tag, so `right` has its own.
CHOICE_LAWS = [
    Law(  # left (arr f) = arr (left f)
        name="left_of_a_function",
        variables={"p": _stage(_A, _B, kind="function")},
        source=SumOf(_A, _X),
        lhs=_left(_P),
        rhs=Mapped("left", _P),
        calls="same",
    ),
    Law(  # left (f >>> g) = left f >>> left g
        name="left_of_chain",
        variables={"f": _stage(_A, _B, few=True), "g": _stage(_B, _C, few=True)},
        source=SumOf(_A, _X),
        lhs=_row(_left(_F), _left(_G)),
        rhs=_left(_row(_F, _G)),
        calls="same",
    ),
    Law(  # f >>> arr Left = arr Left >>> left f; a node holds no type, so the other tag has the type of the item
        name="to_left_then_left",
        variables={"f": _stage(_A, _A)},
        source=_A,
        lhs=_row(_F, _TO_LEFT),
        rhs=_row(_TO_LEFT, _left(_F)),
        calls="same",
    ),
    Law(
        name="to_right_then_right",
        variables={"f": _stage(_A, _A)},
        source=_A,
        lhs=_row(_F, _TO_RIGHT),
        rhs=_row(_TO_RIGHT, _right(_F)),
        calls="same",
    ),
    Law(
        name="right_of_chain",
        variables={"f": _stage(_A, _B, few=True), "g": _stage(_B, _C, few=True)},
        source=SumOf(_X, _A),
        lhs=_row(_right(_F), _right(_G)),
        rhs=_right(_row(_F, _G)),
        calls="same",
    ),
    # an item of the other tag passes, and f is not called
    Law(
        name="left_passes_the_right_tag",
        variables={"f": _stage(_A, _A)},
        source=_A,
        lhs=_row(_TO_RIGHT, _left(_F)),
        rhs=_TO_RIGHT,
        calls="same",
    ),
    Law(
        name="right_passes_the_left_tag",
        variables={"f": _stage(_A, _A)},
        source=_A,
        lhs=_row(_TO_LEFT, _right(_F)),
        rhs=_TO_LEFT,
        calls="same",
    ),
    Law(  # left f >>> arr (id +++ g) = arr (id +++ g) >>> left f
        name="left_commutes_with_right_of_a_function",
        variables={"f": _stage(_A, _B), "p": _stage(_C, _D, kind="function")},
        source=SumOf(_A, _C),
        lhs=_row(_left(_F), Mapped("right", _P)),
        rhs=_row(Mapped("right", _P), _left(_F)),
        calls="same",
    ),
    # an item has one tag, so the same holds for any stage on the other one, and it keeps the calls
    Law(
        name="left_and_right_commute",
        variables={"f": _stage(_A, _B, few=True), "g": _stage(_C, _D, few=True)},
        source=SumOf(_A, _C),
        lhs=_row(_left(_F), _right(_G)),
        rhs=_row(_right(_G), _left(_F)),
        calls="same",
    ),
    Law(  # left (left f) >>> arr assocsum = arr assocsum >>> left f
        name="left_left_then_assoc_sum",
        variables={"f": _stage(_A, _B)},
        source=SumOf(SumOf(_A, _X), _Y),
        lhs=_row(_left(_left(_F)), _ASSOC_SUM),
        rhs=_row(_ASSOC_SUM, _left(_F)),
        calls="same",
    ),
    Law(  # f +++ g = left f >>> right g
        name="route_is_left_then_right",
        variables={"f": _stage(_A, _B), "g": _stage(_C, _D)},
        source=SumOf(_A, _C),
        lhs=Route(_F, _G),
        rhs=_row(_left(_F), _right(_G)),
        calls="same",
    ),
    # what the library defines `left` and `right` as: the two sides build one stage, so these are rewrites
    Law(
        name="left_is_route_with_identity",
        variables={"f": _stage(_A, _B)},
        source=SumOf(_A, _X),
        lhs=_left(_F),
        rhs=Route(_F, _IDENTITY),
        calls="same",
    ),
    Law(
        name="right_is_route_with_identity",
        variables={"f": _stage(_A, _B)},
        source=SumOf(_X, _A),
        lhs=_right(_F),
        rhs=Route(_IDENTITY, _F),
        calls="same",
    ),
    Law(
        name="route_of_identities",
        variables={},
        source=SumOf(_A, _C),
        lhs=Route(_IDENTITY, _IDENTITY),
        rhs=_IDENTITY,
        calls="same",
    ),
    Law(  # `untag` is natural: a stage on either tag may as well run on the untagged item
        name="untag_is_natural",
        variables={"f": _stage(_A, _B)},
        source=SumOf(_A, _A),
        lhs=_row(Route(_F, _F), _UNTAG),
        rhs=_row(_UNTAG, _F),
        calls="same",
    ),
    Law(
        name="lifted_route_distributes",
        variables={"f": _stage(_A, _B), "g": _stage(_C, _D)},
        source=PairOf(SumOf(_A, _C), _X),
        lhs=_first(Route(_F, _G)),
        rhs=_row(_DIST, Route(_first(_F), _first(_G)), _UNDIST),
        calls="same",
    ),
    Law(  # between the two rearrangements of a pair of a tagged item
        name="product_of_route_distributes",
        variables={"f": _stage(_A, _B, few=True), "g": _stage(_C, _D, few=True), "h": _stage(_E, _Y, few=True)},
        source=PairOf(SumOf(_A, _C), _E),
        lhs=Product(Route(_F, _G), _H),
        rhs=_row(_DIST, Route(Product(_F, _H), Product(_G, _H)), _UNDIST),
        calls="same",
    ),
]

# The laws of the pure stages alone, without a variable, which the enumeration of small terms found
# (`docs/decisions/law-enumeration.md`): `swap` undoes itself, a copy is the same swapped and gives the item back
# from either element, and a tag that was put on is taken off.
PLUMBING_LAWS = [
    Law(
        name="swap_undoes_swap",
        variables={},
        source=PairOf(_A, _C),
        lhs=_row(_SWAP, _SWAP),
        rhs=_IDENTITY,
        calls="same",
    ),
    Law(name="swap_then_fst", variables={}, source=PairOf(_A, _C), lhs=_row(_SWAP, _FST), rhs=_SND, calls="same"),
    Law(name="swap_then_snd", variables={}, source=PairOf(_A, _C), lhs=_row(_SWAP, _SND), rhs=_FST, calls="same"),
    Law(name="copy_is_symmetric", variables={}, source=_A, lhs=_row(_DUPLICATE, _SWAP), rhs=_DUPLICATE, calls="same"),
    Law(name="fst_undoes_copy", variables={}, source=_A, lhs=_row(_DUPLICATE, _FST), rhs=_IDENTITY, calls="same"),
    Law(name="snd_undoes_copy", variables={}, source=_A, lhs=_row(_DUPLICATE, _SND), rhs=_IDENTITY, calls="same"),
    Law(name="untag_undoes_to_left", variables={}, source=_A, lhs=_row(_TO_LEFT, _UNTAG), rhs=_IDENTITY, calls="same"),
    Law(
        name="untag_undoes_to_right", variables={}, source=_A, lhs=_row(_TO_RIGHT, _UNTAG), rhs=_IDENTITY, calls="same"
    ),
    Law(
        name="untag_undoes_tag_by",
        variables={},
        source=_A,
        lhs=_row(_TAG_BY_DIGEST, _UNTAG),
        rhs=_IDENTITY,
        calls="same",
    ),
]

# `gather` has no published set of laws: the first three are what an enumeration of small terms found, the next
# three one of them where the gather is lifted, mirrored or in a branch of a product, and the next five say what
# the list of each other combinator is. The last one is the other half of the first one: `gather` and a `flatten`
# behind a stage undo each other. A list is compared as a bag (`items.bag_of`).
GATHER_LAWS = [
    Law(
        name="flattening_undoes_gather",
        variables={"f": _stage(_A, _B)},
        source=_A,
        lhs=_row(Gather(_F), _FLATTEN),
        rhs=_F,
        calls="same",
    ),
    Law(
        name="gathers_compose",
        variables={"f": _stage(_A, _B, few=True), "h": _stage(_B, _C, few=True)},
        source=_A,
        lhs=_row(Gather(_F), Gather(_row(_FLATTEN, _H))),
        rhs=Gather(_row(_F, _H)),
        calls="same",
    ),
    Law(
        name="stage_of_one_output_moves_into_gather",
        variables={"g": _stage(_A, _B, kind="exactly one output"), "f": _stage(_B, _C)},
        source=_A,
        lhs=_row(_G, Gather(_F)),
        rhs=Gather(_row(_G, _F)),
        calls="same",
    ),
    Law(
        name="flattening_undoes_lifted_gather",
        variables={"f": _stage(_A, _B)},
        source=PairOf(_A, _X),
        lhs=_row(_first(Gather(_F)), _first(_FLATTEN)),
        rhs=_first(_F),
        calls="same",
    ),
    Law(
        name="flattening_undoes_gather_in_branch",
        variables={"f": _stage(_A, _B)},
        source=PairOf(_A, _X),
        lhs=_row(Product(Gather(_F), _IDENTITY), _first(_FLATTEN)),
        rhs=_first(_F),
        calls="same",
    ),
    Law(
        name="flattening_undoes_mirrored_gather",
        variables={"f": _stage(_A, _B)},
        source=PairOf(_X, _A),
        lhs=_row(_second(Gather(_F)), _second(_FLATTEN)),
        rhs=_second(_F),
        calls="same",
    ),
    Law(
        name="gather_of_one_to_one_stage",
        variables={"g": _stage(_A, _B, kind="exactly one output")},
        source=_A,
        lhs=Gather(_G),
        rhs=_row(_G, _SINGLETON),
        calls="same",
    ),
    Law(  # the list of a product is every pair of the lists of its branches
        name="gather_of_product",
        variables={"f": _stage(_A, _B, few=True), "g": _stage(_C, _D, few=True)},
        source=PairOf(_A, _C),
        lhs=Gather(Product(_F, _G)),
        rhs=_row(Product(Gather(_F), Gather(_G)), Plumbing("cartesian")),
        calls="same",
    ),
    Law(  # the list of a route is the list of the chosen branch with its tag on every item
        name="gather_of_route",
        variables={"f": _stage(_A, _B), "g": _stage(_C, _D)},
        source=SumOf(_A, _C),
        lhs=Gather(Route(_F, _G)),
        rhs=_row(Route(Gather(_F), Gather(_G)), Plumbing("spread")),
        calls="same",
    ),
    Law(  # a function after the body is that function on every item of the list
        name="gather_is_natural",
        variables={"f": _stage(_A, _B), "p": _stage(_B, _C, kind="function")},
        source=_A,
        lhs=Gather(_row(_F, _P)),
        rhs=_row(Gather(_F), Mapped("each", _P)),
        calls="same",
    ),
    Law(  # a gather of a gather is the list in a list
        name="gather_of_gather",
        variables={"f": _stage(_A, _B)},
        source=_A,
        lhs=Gather(Gather(_F)),
        rhs=_row(Gather(_F), _SINGLETON),
        calls="same",
    ),
    Law(
        name="gather_undoes_flattening",
        variables={},
        source=ListOf(_A),
        lhs=Gather(_FLATTEN),
        rhs=_IDENTITY,
        calls="same",
    ),
]

# `loop` is an iteration as of an Elgot monad: fixpoint, naturality, codiagonal and uniformity are its axioms,
# and dinaturality follows from them. The last three are a lifted loop against the other ways to keep an element.
LOOP_LAWS = [
    Law(
        name="loop_without_feedback",
        variables={"f": _stage(_A, _A)},
        source=_A,
        lhs=Loop(_row(_F, _TO_RIGHT)),
        rhs=_F,
        calls="same",
    ),
    Law(  # fixpoint: loop f = f >>> left (loop f) >>> untag
        name="loop_unfolds",
        variables=_BODY,
        source=_FUELLED_ITEM,
        lhs=Loop(_FUELLED),
        rhs=_row(_FUELLED, _left(Loop(_FUELLED)), _UNTAG),
        calls="same",
    ),
    Law(
        name="loop_is_natural_in_the_exit",
        variables={**_BODY, "h": _stage(_B, _C, few=True)},
        source=_FUELLED_ITEM,
        lhs=_row(Loop(_FUELLED), _H),
        rhs=Loop(_row(_FUELLED, _right(_H))),
        calls="same",
    ),
    Law(  # dinaturality: what runs on the feedback may as well run in front of the body
        name="loop_is_dinatural",
        variables={**_BODY, "h": _stage(_A, _A, few=True)},
        source=_FUELLED_ITEM,
        lhs=_row(_first(_H), Loop(_row(_FUELLED, _left(_first(_H))))),
        rhs=Loop(_row(_first(_H), _FUELLED)),
        calls="same",
    ),
    # codiagonal: a loop in a loop is one loop that feeds back what either one does
    Law(
        name="nested_loops_are_one_loop",
        variables={"f": _stage(_A, SumOf(_A, SumOf(_A, _B)), few=True)},
        source=_FUELLED_ITEM,
        lhs=Loop(Loop(_FUELLED_NESTED)),
        rhs=Loop(_row(_FUELLED_NESTED, Plumbing("merge_feedbacks"))),
        calls="same",
    ),
    # uniformity, `loop(g) = h | loop(f)` for a pure h with `h | f = g | left(h)`: for h = fst(), with g the
    # body on the first element and what an item carries along moved into the feedback ...
    Law(
        name="loop_ignores_what_its_items_carry",
        variables=_BODY,
        source=PairOf(_FUELLED_ITEM, _X),
        lhs=Loop(_row(_first(_FUELLED), Plumbing("carry_into_feedback"))),
        rhs=_row(_FST, Loop(_FUELLED)),
        calls="same",
    ),
    # ... and for h = untag(), with g the body on either tag and an item fed back with the tag it came with
    Law(
        name="loop_ignores_the_tag_of_its_items",
        variables=_BODY,
        source=SumOf(_FUELLED_ITEM, _FUELLED_ITEM),
        lhs=Loop(_row(Route(_FUELLED, _FUELLED), Plumbing("regroup_tags"))),
        rhs=_row(_UNTAG, Loop(_FUELLED)),
        calls="same",
    ),
    Law(
        name="lifted_loop_then_fst",
        variables=_BODY,
        source=PairOf(_FUELLED_ITEM, _X),
        lhs=_row(_first(Loop(_FUELLED)), _FST),
        rhs=_row(_FST, Loop(_FUELLED)),
        calls="same",
    ),
    Law(
        name="lifted_loop_is_loop_in_branch",
        variables=_BODY,
        source=PairOf(_FUELLED_ITEM, _X),
        lhs=_first(Loop(_FUELLED)),
        rhs=Product(Loop(_FUELLED), _IDENTITY),
        calls="same",
    ),
    Law(
        name="mirrored_loop_is_swapped_lifted_loop",
        variables=_BODY,
        source=PairOf(_FUELLED_ITEM, _X),
        lhs=_first(Loop(_FUELLED)),
        rhs=_row(_SWAP, _second(Loop(_FUELLED)), _SWAP),
        calls="same",
    ),
]

TERM_LAWS = [
    *CATEGORY_LAWS,
    *LIFTING_LAWS,
    *PRODUCT_LAWS,
    *COPY_AND_DISCARD_LAWS,
    *CALL_SAVING_LAWS,
    *ARROW_LAWS,
    *CHOICE_LAWS,
    *PLUMBING_LAWS,
    *GATHER_LAWS,
    *LOOP_LAWS,
]

# They follow from `second_is_swapped_first` and the laws of `swap`: in three steps the first one, in four the
# second one, with `first_then_fst`.
MIRRORED_LAWS = [
    Law(
        name="first_then_swap",
        variables={"f": _stage(_A, _B)},
        source=PairOf(_A, _X),
        lhs=_row(_first(_F), _SWAP),
        rhs=_row(_SWAP, _second(_F)),
        calls="same",
    ),
    Law(
        name="second_then_snd",
        variables={"f": _stage(_A, _B)},
        source=PairOf(_X, _A),
        lhs=_row(_second(_F), _SND),
        rhs=_row(_SND, _F),
        calls="same",
    ),
]

# Laws of the fuel (`term_stages.spend_fuel`), which is no stage of strom: it lets an exit pass, so a fuelled
# loop without feedback is `loop_without_feedback` behind `fst`.
FUEL_LAWS = [
    Law(
        name="fuelled_loop_of_an_exit",
        variables={},
        source=_FUELLED_ITEM,
        lhs=Loop(_fuelled(_TO_RIGHT)),
        rhs=_FST,
        calls="same",
    ),
    Law(
        name="fuelled_loop_without_feedback",
        variables={"f": _stage(_A, _A)},
        source=_FUELLED_ITEM,
        lhs=Loop(_fuelled(_row(_F, _TO_RIGHT))),
        rhs=_row(_FST, _F),
        calls="same",
    ),
    Law(  # an item leaves this loop with the right tag of the predicate, which tags it the same again
        name="exit_tagged_again",
        variables={},
        source=_FUELLED_ITEM,
        lhs=_row(Loop(_fuelled(_TAG_BY_DIGEST)), _TAG_BY_DIGEST),
        rhs=_row(Loop(_fuelled(_TAG_BY_DIGEST)), _TO_RIGHT),
        calls="same",
    ),
]

# The fuel feeds every item of this loop back once and drops it then: a stage without outputs, which absorbs
# what stands around it.
_NEVER_EXITS = Loop(_fuelled(_TO_LEFT))

NO_OUTPUTS_LAWS = [
    Law(  # the side without f saves its calls
        name="no_outputs_after_a_stage",
        variables={"f": _stage(_A, _A, few=True)},
        source=_FUELLED_ITEM,
        lhs=Loop(_fuelled(_row(_F, _TO_LEFT))),
        rhs=_NEVER_EXITS,
        calls="no more on the right",
    ),
    Law(  # for an item that is an int as its fuel is
        name="no_outputs_after_swap",
        variables={},
        source=PairOf(INT, INT),
        lhs=_row(_SWAP, _NEVER_EXITS),
        rhs=_NEVER_EXITS,
        calls="same",
    ),
    Law(
        name="no_outputs_then_to_right",
        variables={},
        source=_FUELLED_ITEM,
        lhs=_row(_NEVER_EXITS, _TO_RIGHT),
        rhs=_row(_NEVER_EXITS, _TO_LEFT),
        calls="same",
    ),
    Law(
        name="no_outputs_then_tag_by",
        variables={},
        source=_FUELLED_ITEM,
        lhs=_row(_NEVER_EXITS, _TAG_BY_DIGEST),
        rhs=_row(_NEVER_EXITS, _TO_LEFT),
        calls="same",
    ),
    Law(
        name="no_outputs_then_a_stage",
        variables={"f": _stage(_A, _A)},
        source=_FUELLED_ITEM,
        lhs=_row(_NEVER_EXITS, _F),
        rhs=_NEVER_EXITS,
        calls="same",
    ),
]

ACCEPTED_LAWS = [*MIRRORED_LAWS, *FUEL_LAWS, *NO_OUTPUTS_LAWS]

LAWS = [*TERM_LAWS, *ACCEPTED_LAWS]
"""Every law: what is tested, and what the enumerator of small terms explains an equation with."""
