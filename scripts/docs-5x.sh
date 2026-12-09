#!/usr/bin/env bash
set -euo pipefail

case "${1:?docs component required}" in
  sphinx-configure)
    mkdir -p "$HOME/build"
    cd "$HOME/build"
    cmake -DOPENCV_ENABLE_NONFREE=ON -DBUILD_DOCS_JS_BINDINGS=OFF \
      -DBUILD_SHARED_LIBS=ON -DBUILD_DOCS=ON -DOPENCV_DOCS_HAVE_DOT=YES \
      -DBUILD_TESTS=ON -DWITH_OPENNI2=ON -DWITH_GDCM=ON \
      -DPYTHON_DEFAULT_EXECUTABLE=/usr/bin/python3 \
      -DOPENCV_EXTRA_MODULES_PATH="$HOME/opencv_contrib/modules" -DWITH_GDAL=ON \
      -DBUILD_EXAMPLES=ON -DBUILD_PERF_TESTS=ON -DWITH_IPP=OFF \
      -DDOXYGEN_EXECUTABLE=/opt/doxygen-1.12.0/bin/doxygen \
      -DSPHINX_BUILD=/opt/sphinx-venv/bin/sphinx-build -DSPHINX_BUILD_DIAGRAMS=ON \
      -DSPHINX_STAGE_OPENCV_JS=OFF -DSPHINX_JOBS="$(nproc)" "$HOME/opencv"
    ;;
  sphinx)
    cd "$HOME/build"
    cmake --build . --config release --target sphinx -- -j"$(nproc)" 2>&1 | tee log.txt
    test -s docs_sphinx/html/index.html
    ;;
  js)
    mkdir -p "$HOME/build"
    cd "$HOME/build"
    emcmake python ../opencv/platforms/js/build_js.py js --build_test
    ;;
  js-test)
    cd "$HOME/build/js/bin"
    npm install
    node tests.js
    test -s opencv.js
    ;;
  javadoc)
    mkdir -p "$HOME/opencv-build"
    cd "$HOME/opencv-build"
    cmake -DBUILD_SHARED_LIBS=OFF -DBUILD_opencv_java=ON -DCMAKE_BUILD_TYPE=Release \
      -DOPENCV_EXTRA_MODULES_PATH="$HOME/opencv_contrib/modules" \
      -DANT_EXECUTABLE=/usr/bin/ant "$HOME/opencv"
    cmake --build . --target opencv_java_jar
    cd modules/java/jar/opencv
    ant javadoc
    test -s "$HOME/opencv-build/doc/doxygen/html/javadoc/index.html"
    ;;
  assemble)
    cd "${2:?artifact staging directory required}"
    test -s doc/doxygen/html/index.html
    test -s doc/doxygen/html/javadoc/index.html
    test -s js/bin/opencv.js
    install -m 644 js/bin/opencv.js doc/doxygen/html/opencv.js
    install -m 644 js/bin/opencv.js doc/doxygen/html/js_tutorials/opencv.js
    ;;
  *)
    echo "Unknown docs component: $1" >&2
    exit 2
    ;;
esac
