"""Generates the 6510 code that recolours the cells with animated colours.

Cells that always change together form a group. The code loads the colour of
each group from a table, indexed by the driver, and stores it to all its cells:

        ldx level       ; once per driver
        lda table,x     ; once per group
        sta cell        ; once per cell
        ...
        rts

There is one routine for each of the two screen buffers.
"""
SCREEN_MEMORY, COLOUR_MEMORY = 0, 1                 # where a group stores its colours

FIRST_DRIVER_ADDRESS = 0x18                         # 'fire_level' in the player, zero page
COLOUR_MEMORY_ADDRESS = 0xd800
VALUES_PER_GROUP = 8

LDX_ZEROPAGE, LDA_ABSOLUTE_X, STA_ABSOLUTE, JMP, RTS = 0xa6, 0xbd, 0x8d, 0x4c, 0x60
JUMP_SIZE = 3


def low_high(address):
    """Split an address into the two bytes the 6510 expects."""
    return [address & 255, address >> 8]


class Recolouring:
    """Collects the animated cells of a scene and generates the code for them."""

    def __init__(self):
        self._groups = {}

    def add(self, driver, target, values, cell):
        """Let a cell of the screen follow the driver."""
        self._groups.setdefault((driver, target, tuple(int(v) for v in values)), []).append(cell)

    @property
    def group_count(self):
        """Number of groups that change together."""
        return len(self._groups)

    @property
    def cell_count(self):
        """Number of cells that change, counted per colour store."""
        return sum(len(cells) for cells in self._groups.values())

    def assemble(self, address, first_screen, second_screen):
        """The code for the given address: two jumps, the tables, two routines."""
        groups = sorted(self._groups.items())
        table = address + 2 * JUMP_SIZE
        table_data = [value for (_, _, values), _ in groups for value in values]
        first_routine = self._routine(groups, table, first_screen)
        second_routine = self._routine(groups, table, second_screen)
        first_address = table + len(table_data)
        second_address = first_address + len(first_routine)
        return bytes([JMP, *low_high(first_address), JMP, *low_high(second_address)]
                     + table_data + first_routine + second_routine)

    @staticmethod
    def _routine(groups, table, screen):
        code, loaded_driver = [], None
        for number, ((driver, target, _), cells) in enumerate(groups):
            if driver != loaded_driver:
                code += [LDX_ZEROPAGE, FIRST_DRIVER_ADDRESS + driver]
                loaded_driver = driver
            code += [LDA_ABSOLUTE_X, *low_high(table + number * VALUES_PER_GROUP)]
            memory = COLOUR_MEMORY_ADDRESS if target == COLOUR_MEMORY else screen
            for cell in cells:
                code += [STA_ABSOLUTE, *low_high(memory + cell)]
        return code + [RTS]
