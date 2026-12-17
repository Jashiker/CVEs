library ieee;
use ieee.std_logic_1164.all;

package neorv32_imem_image is

type rom_t is array (0 to 255) of std_ulogic_vector(31 downto 0);
constant image_size_c : natural := 80;
constant image_data_c : rom_t := (
x"000002b7",
x"04c28293",
x"30529073",
x"fffb02b7",
x"00028293",
x"00428493",
x"0002a503",
x"02051663",
x"00b00693",
x"00200313",
x"0062a023",
x"0002a583",
x"00100313",
x"0062a023",
x"0002a603",
x"0004a023",
x"0002a703",
x"0040006f",
x"0000006f",
x"0000006f",
others => (others => '-')
);

end package;
