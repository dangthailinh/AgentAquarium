# Paint the original fish, snail and bottom habitat in Unreal's 850px import format.
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
$dir = Join-Path $PSScriptRoot 'fish'
[IO.Directory]::CreateDirectory($dir) | Out-Null

function Stroke($color, $size, $xy) {
    $points = [Drawing.PointF[]]@(for($i=0; $i -lt $xy.Count; $i+=2) {
        [Drawing.PointF]::new($xy[$i],$xy[$i+1])
    })
    $ink = [Drawing.ColorTranslator]::FromHtml("#$color")
    foreach ($layer in @(1.2,1.08,1)) {
        $opacity = if ($layer -eq 1) {210} else {66}
        $pen=[Drawing.Pen]::new([Drawing.Color]::FromArgb($opacity,$ink),$size*$layer)
        $pen.StartCap = $pen.EndCap = [Drawing.Drawing2D.LineCap]::Round
        $pen.LineJoin = [Drawing.Drawing2D.LineJoin]::Round
        $g.DrawCurve($pen,$points,0.43)
        $pen.Dispose()
    }
}
function Blob($color, $x,$y,$r) {
    $brush = [Drawing.SolidBrush]::new([Drawing.ColorTranslator]::FromHtml("#$color"))
    $g.FillEllipse($brush, [float]($x-$r),[float]($y-$r),[float](2*$r),[float](2*$r))
    $brush.Dispose()
}
function Eye($x,$y,$r,$dx,$dy) {
    Blob 15111C $x $y $r
    Blob FFE5CF $x $y ($r*.88)
    Blob '100E17' ($x+$dx) ($y+$dy) ($r*.57)
    Blob FFFFFF ($x+$dx+$r*.15) ($y+$dy-$r*.38) ($r*.21)
}
function Paint($id,$draw) {
    $bmp=[Drawing.Bitmap]::new(850,850)
    $g=[Drawing.Graphics]::FromImage($bmp)
    $g.SmoothingMode=[Drawing.Drawing2D.SmoothingMode]::AntiAlias
    & $draw
    $bmp.Save((Join-Path $dir "$id.png"),[Drawing.Imaging.ImageFormat]::Png)
    $g.Dispose()
    $bmp.Dispose()
}
# Shopkeeper snail
Paint 0 {
    Stroke 'FCC866' 64 @(111,410,165,620,366,657,754,632,501,534,230,532,246,360)
    Stroke 'FF6957' 65 @(334,576,293,403,352,245,564,203,671,390,585,528,425,518,394,383,473,336,521,408)
    Stroke 'A4D490' 32 @(141,502,198,534,257,488)
    Eye 104 346 71 -11 -5
    Eye 245 304 50 9 8
}
# Pout
Paint 1 {
    Stroke '489EBA' 55 @(329,322,318,141,437,117,536,170,500,283)
    Stroke 'F05243' 69 @(594,378,775,246,721,355,790,347,686,462,764,570,738,660,582,529)
    Stroke '296293' 52 @(272,271,482,249,610,325,637,545,521,670,290,665)
    Stroke '78C6AA' 79 @(311,658,140,622,81,530,219,495,93,380,226,251,340,286,345,542,306,658)
    Stroke '87D2EE' 38 @(412,312,480,363,423,403,498,474,444,509,493,576,431,621)
    Eye 118 333 74 -9 9
    Eye 282 387 37 4 -7
}
# Salted Egg
Paint 2 {
    Stroke 'FA7542' 57 @(573,485,754,298,761,545,587,503,732,661)
    Stroke 'FFD252' 75 @(102,435,170,271,335,193,525,267,614,412,566,560,367,654,153,597,100,446)
    Stroke 'FF9932' 44 @(380,302,468,296,513,389,440,460,363,415,405,383)
    Stroke 'F87973' 49 @(90,449,197,436,138,499,225,518)
    Eye 158 294 65 -7 3
    Eye 289 311 79 -9 14
}
# Flip Flop
Paint 3 {
    Stroke 'EF5486' 49 @(589,421,707,298,795,319,693,441,770,591,654,562,573,485)
    Stroke 'B87FEA' 62 @(68,415,265,315,518,338,656,479,482,536,202,507,74,428)
    Stroke 'EBB7F2' 40 @(288,342,355,190,426,318,483,218,529,325)
    Stroke 'E7B6F4' 40 @(347,514,374,633,488,543)
    Stroke 'C07190' 30 @(64,448,156,456,226,435)
    Eye 134 347 57 7 9
    Eye 259 342 30 -5 -5
}
# Whiskers
Paint 4 {
    Stroke '61CCAB' 60 @(522,343,748,219,709,394,765,553,540,477)
    Stroke '43A2B2' 81 @(153,451,231,264,422,263,603,360,568,487,318,605,131,545,162,397)
    Stroke 'ABDD69' 33 @(246,498,137,557,44,672)
    Stroke 'ABDD69' 30 @(295,505,265,655,199,759)
    Stroke 'D1F086' 41 @(395,371,482,311,470,434,398,449)
    Eye 154 319 87 -4 -12
    Eye 312 342 53 9 8
}
# Narrowleaf
Paint 5 {
    Stroke '99D853' 62 @(128,477,266,242,391,165,523,258,604,468,419,627,261,642,120,489)
    Stroke '23AC7F' 56 @(589,456,785,197,709,424,764,647,620,509)
    Stroke '77C274' 35 @(264,490,511,419,426,306,392,457,496,524)
    Stroke 'FE896C' 47 @(83,451,182,455,113,523)
    Eye 185 339 48 5 7
    Eye 286 280 67 -11 8
}
# Bubble
Paint 6 {
    Stroke 'EF6D9C' 48 @(550,410,686,211,781,350,666,431,759,609,619,660,545,511)
    Stroke 'FF97BF' 70 @(102,430,161,290,357,232,541,338,581,489,478,594,298,547,119,478)
    Stroke 'F8DA7C' 35 @(320,235,297,153,372,184,408,86,452,217)
    Stroke 'DF7093' 43 @(352,367,451,473,363,499,331,395)
    Stroke 'CF4E86' 34 @(185,472,154,420,105,477,174,493)
    Eye 147 321 71 8 7
    Eye 277 334 39 -6 -4
}
# Baguette
Paint 7 {
    Stroke 'FAAA45' 77 @(547,382,772,288,735,426,786,594,565,503)
    Stroke 'E39C55' 74 @(82,471,150,323,261,288,302,200,406,297,504,258,635,401,502,583,188,575,94,478)
    Stroke 'FFD986' 43 @(312,329,372,379,336,482,462,374,495,466)
    Stroke 'F1806D' 38 @(79,472,168,490,230,465)
    Eye 155 332 65 3 -7
    Eye 260 370 47 -11 3
}
# The five drawings share a pivot. Only the jaws, eyes, fins and throat move.
function Mouth($ink,$lip,$cheek,$fang) {
    $top = @(412,353,289,443,428)[$pose]
    $bottom = @(513,589,673,459,457)[$pose]
    $hinge = @(240,306,379,254,273)[$pose]
    $tip = @(95,75,55,84,91)[$pose]
    $throat = if ($pose -eq 4) {694} else {$bottom+55}
    Stroke $ink 58 @($cheek,267,184,($top-64),$tip,$top,$hinge,454,($tip+29),$bottom,231,$throat,392,$belly)
    if ($pose -in @(1,2)) {
        Stroke '671D42' 33 @(($tip+15),($top+6),($hinge-15),455,($tip+42),($bottom-6))
        Stroke 'FF6475' 31 @(($tip+48),($bottom-15),($hinge-79),($bottom-71))
        Stroke $lip 42 @($tip,$top,146,($top+20),($hinge-7),445)
        Stroke $lip 37 @(($tip+29),$bottom,($hinge-24),483)
        if ($fang) {
            Stroke 'FFF4CB' 31 @(108,($top+22),124,($top+99),169,($top+48),196,($top+118),236,($top+80))
            Stroke 'FFF4CB' 25 @(141,($bottom-32),157,($bottom-98),195,($bottom-74))
        }
    } elseif ($pose -gt 2) {
        Stroke $lip 43 @(76,431,124,458,204,459,275,429)
        Stroke '561C39' 16 @(79,433,141,454,204,451,256,432)
        if ($pose -eq 3) {
            Stroke FFEE9A 22 @(44,362,91,395)
            Stroke FFE6C5 19 @(25,442,55,444)
            Stroke FFEE9A 19 @(48,525,82,494)
        }
    } elseif ($fang) {
        Stroke 'FFF3C5' 32 @(126,421,149,479,191,442,208,489,239,455)
    } else {
        Stroke $lip 47 @(95,409,202,452,113,518)
    }
    if ($pose -eq 4) {
        Stroke $lip 32 @(241,559,298,647,445,675)
        Stroke 'FFF5C6' 19 @(252,649,286,682,345,698)
    }
}
function Look($x,$y,$r,$smallX,$smallY,$little) {
    if ($pose -eq 3) {
        Stroke '181125' 35 @(($x-44),($y-36),($x+30),$y,($x-48),($y+34))
        Stroke '181125' 26 @(($smallX-20),($smallY-24),($smallX+22),$smallY,($smallX-19),($smallY+19))
    } else {
        $up = @(0,24,61,-9,-19)[$pose]
        $pupil = @(7,15,15,-8,-22)[$pose]
        Eye $x ($y-$up) $r -14 $pupil
        Eye $smallX ($smallY-$up*.65) $little 8 -3
    }
}
foreach ($pose in 0..4) {
    $suffix = if ($pose) {"-bite$pose"} else {''}
    $belly = @(605,655,713,632,758)[$pose]
    # Milk Tooth
    Paint "8$suffix" {
        Stroke 'F54A34' 55 @(583,425,737,228,754,369,677,457,771,657,606,537)
        Stroke 'EF775E' 64 @(312,(291-$pose*7),457,261,605,362,636,492,523,($belly-48),392,$belly)
        Mouth 'EF775E' 'FF9163' 312 $true
        Stroke 'C23B46' 42 @(384,293,512,117,551,314)
        Stroke 'F3B372' 28 @(453,383,512,424,451,491)
        Look 206 303 81 357 322 35
    }
    # Lantern, a violet ambusher with a wobbly lantern.
    Paint "12$suffix" {
        Stroke 'CA6BBB' 55 @(579,417,731,292,782,396,712,467,773,547,715,612,587,536)
        Stroke 'AE86F5' 72 @(289,266,425,209,590,251,659,411,603,587,480,$belly,392,$belly)
        Stroke '955BC8' 38 @(445,258,420,140,281,88,135,114,102,209)
        Mouth 'AE86F5' 'FA83AD' 296 $true
        Stroke 'D6B2FF' 47 @(490,344,571,425,476,467,565,535)
        Stroke 'FFC774' 31 @(383,($belly-11),344,($belly+45),303,($belly+28))
        Blob 'FFA53A' 100 201 72
        Blob 'FFEC59' 96 195 60
        Blob 'FFFFE9' 82 176 23
        Look 213 302 73 371 264 47
    }
    # Wide Lip, a round turquoise vacuum with thick rubbery lips.
    Paint "13$suffix" {
        Stroke '69DE8C' 63 @(613,386,775,264,702,446,787,578,633,500)
        Stroke '46D6CB' 68 @(269,268,387,152,565,178,667,391,607,561,502,($belly+25),392,$belly)
        Stroke 'FFB659' 44 @(373,178,429,72,481,168,564,90,558,201)
        Mouth '46D6CB' 'FF8093' 292 $false
        Stroke 'B4F783' 38 @(514,319,568,364,552,444,484,477,450,392,496,375)
        Blob FFE88E 613 435 25
        Blob FFE88E 572 509 19
        if ($pose -in @(1,2)) {
            Stroke 'B7F5FF' 18 @(29,393,102,418,178,430)
            Stroke '63D6FF' 24 @(26,484,137,468,201,468)
            Stroke 'D1FFFF' 18 @(53,541,144,500)
        } elseif ($pose -eq 0) {
            Blob 'FF8093' 106 420 49
            Blob 'FF889F' 123 (510-$pose*7) 49
        }
        Look 178 299 64 334 260 91
    }
    # Dart, a long yellow sprinter with two swept-back fins.
    Paint "14$suffix" {
        Stroke 'FF7145' 50 @(586,410,804,228,732,434,793,575,576,500)
        Stroke 'FFD451' 55 @(269,263,452,311,663,408,648,490,392,$belly)
        Stroke 'FB9146' 36 @(378,320,576,177,510,355,650,311,588,394)
        Mouth 'FFD451' 'F98D32' 271 $true
        Stroke 'F17D36' 36 @(430,394,511,438,438,523)
        Stroke 'FB9A47' 32 @(527,394,589,444,527,500)
        Look 178 314 56 295 325 32
        Stroke 'D57338' 24 @(135,(235-$pose*6),215,(260-$pose*6))
    }
}
# Grass with tangled leaves, grazed by Narrowleaf.
Paint 9 {
    Stroke '166D67' 40 @(413,790,419,521,509,377,437,226,492,61)
    Stroke '53C795' 48 @(422,761,352,566,219,385,227,232,328,349,309,493,418,696)
    Stroke '3DB5A0' 46 @(442,738,544,587,547,481,712,274,696,432,556,531)
    Stroke '9AE88D' 34 @(397,780,370,643,194,639,103,494,235,543,303,631)
    Stroke '8BD891' 38 @(469,759,511,718,689,656,749,562,672,564,516,685)
    Stroke '549C72' 32 @(184,787,440,772,661,799)
}
# A curly mat of algae.
Paint 10 {
    Stroke '327D6A' 84 @(131,740,252,588,470,652,600,521,742,698,439,726,174,744)
    Stroke 'A1CF68' 45 @(113,658,97,425,266,533,262,658,358,330,492,245,499,408,373,436,433,644,539,510,619,626,704,444,748,592)
    Stroke '56BF84' 32 @(260,559,204,366,311,177,239,127,162,253)
    Stroke '6EAF5D' 38 @(531,476,666,252,758,339,654,358)
    Blob 'D5EE80' 216 598 27
    Blob 'DDEA91' 502 638 22
}
# A little arch of pebbles with roots on top, built by the bottom dwellers.
Paint 11 {
    Stroke '7F646C' 94 @(113,728,219,513,320,418,602,429,735,706)
    Stroke 'DE9B68' 53 @(122,688,107,524,265,453,294,603,97,698,227,731)
    Stroke 'C59281' 51 @(215,427,216,322,476,275,531,413,346,463,258,453)
    Stroke 'E1AC85' 56 @(545,438,576,313,728,387,698,506,574,478,628,685,743,656,692,539)
    Stroke '9ACA75' 39 @(274,287,174,164,284,198,357,268,419,72,506,136,386,263,580,208)
    Blob 'FFE0A7' 310 337 24
    Blob 'FFE0A7' 648 431 21
}

# Additional planted beds. Width and curl vary around the vein of each leaf.
function Leaf([double]$x,[double]$y,[double]$dx,[double]$dy,[double]$width,[double]$bend,$ink,$vein) {
    $len=[math]::Sqrt($dx*$dx+$dy*$dy)
    $nx=-$dy/$len
    $ny=$dx/$len
    $points=[Collections.Generic.List[Drawing.PointF]]::new()
    foreach($side in @(1,-1)) {
        for($k=0;$k -le 18;$k++) {
            $t=if($side -eq 1){$k/18}else{1-$k/18}
            $off=[math]::Sin($t*[math]::PI)*($bend+$side*$width*(.62+.7*$t))
            $points.Add([Drawing.PointF]::new(($x+$dx*$t+$nx*$off),($y+$dy*$t+$ny*$off)))
        }
    }
    $brush=[Drawing.SolidBrush]::new([Drawing.ColorTranslator]::FromHtml("#$ink"))
    $g.FillPolygon($brush,$points.ToArray())
    $brush.Dispose()
    Stroke $vein 6 @($x,$y,($x+.5*$dx+$nx*$bend),($y+.5*$dy+$ny*$bend),($x+.83*$dx+$nx*$bend*.5),($y+.83*$dy+$ny*$bend*.5))
}
Paint 15 {
    for($i=0;$i -lt 15;$i++) {
        $h=365+(137*$i)%365
        $dir=($i-7)*24
        $color=@('196963','268474','33AC87','1A7C70','53BD81')[$i%5]
        Leaf (290+$i*18) 781 $dir (-$h) (22+$i%4*4) (58*[math]::Sin($i*14)) $color '84D591'
    }
    for($i=0;$i -lt 8;$i++){
        Leaf 423 780 (($i-3.6)*92) (-118-($i*59)%167) 37 24 '44AB64' 'A4DE7C'
    }
}
Paint 16 {
    foreach($j in @(-1,1,0)){
        $x=410+$j*135
        $top=124+[math]::Abs($j)*123
        Stroke '368D73' 19 @(415,789,$x,530,($x+21),$top)
        for($i=0;$i -lt 8;$i++){
            $sign=1-2*($i%2)
            $t=$i/9
            $y=736-(731-$top)*$t
            $color=@('218A79','37A686','61CB95','4BB287')[$i%4]
            Leaf ($x+14*$t) $y ($sign*(190-93*$t)) (-95-34*$t) (45-16*$t) ($sign*22) $color 'ABEDAD'
        }
        for($k=0;$k -lt 6;$k++){
            $a=$k*[math]::PI/3
            Blob 'F89181' ($x+21+26*[math]::Cos($a)) ($top+26*[math]::Sin($a)) 18
        }
        Blob 'FFE48B' ($x+21) $top 19
    }
}
Paint 17 {
    foreach($i in @(0,1,2,3,4,5,6)) {
        $h=390+($i*173)%328
        $x=105+101*$i
        $baseX=274+$i*47
        Stroke '297B55' 13 @($baseX,781,(($baseX+$x)/2),(781-$h/2),$x,(781-$h))
        for($j=0;$j -lt 12;$j++){
            $t=$j/12
            $side=1-2*($j%2)
            Leaf ($baseX+($x-$baseX)*$t) (780-$t*$h) ($side*(105-45*$t)) -74 20 (-18*$side) (@('459841','86C448','5EBE67')[$j%3]) 'C2DF73'
        }
    }
}
Paint 18 {
    for($k=0;$k -lt 29;$k++){
        $x=102+($k*127)%660
        $y=767-($k*33)%75
        $color=@('7BB951','55B885','369A6A','92BD45')[$k%4]
        Leaf $x $y (($x-425)*.21) (-120-($k*81)%298) 34 (42*[math]::Cos($k)) $color 'D0E875'
        if ($k%4 -eq 0){ Blob 'F5CB62' $x ($y-133) 20 }
    }
}
Paint 19 {
    for($i=0;$i -lt 16;$i++){
        $x=93+$i*44
        $z=341+($i*61)%424
        Stroke '98BC75' 7 @($x,128,($x+23),248,($x-7),($z-98),($x+14),$z)
        Leaf $x 118 (55-($i%2)*110) (128+($i*97)%120) 26 18 '528F65' 'A7CF76'
    }
    foreach($i in @(0,1,2,3,4)){
        $x=135+140*$i
        Leaf $x 132 -110 -59 39 -12 '238069' '95D782'
        Leaf $x 132 126 -71 45 9 '68B452' 'B9EA82'
        Blob 'FDD788' $x 105 21
    }
}
