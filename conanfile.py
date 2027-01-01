import os
from pathlib import Path

from conan import ConanFile
from conan.errors import ConanInvalidConfiguration
from conan.tools.apple import fix_apple_shared_install_name
from conan.tools.build import check_min_cppstd
from conan.tools.cmake import CMake, CMakeDeps, CMakeToolchain, cmake_layout
from conan.tools.files import (
    apply_conandata_patches,
    chdir,
    copy,
    export_conandata_patches,
    get,
    replace_in_file,
    rm,
    rmdir,
)
from conan.tools.microsoft import is_msvc
from conan.tools.scm import Version

required_conan_version = ">=2.35"


class CapnprotoConan(ConanFile):
    version = "master"
    name = "capnproto"
    description = "Cap'n Proto serialization/RPC system."
    license = "MIT"
    topics = ("serialization", "rpc")
    homepage = "https://capnproto.org"
    url = "https://github.com/conan-io/conan-center-index"
    package_type = "library"
    settings = "os", "arch", "compiler", "build_type"
    options = {
        "shared": [True, False],
        "fPIC": [True, False],
        "with_openssl": [True, False],
        "with_exception": [True, False],
        "with_zlib": [True, False],
    }
    default_options = {
        "shared": False,
        "fPIC": True,
        "with_openssl": False,
        "with_exception": False,
        "with_zlib": False,
    }

    exports_sources = (
        "CMakeLists.txt",
        "LICENSE",
        "c++/*",
    )

    def config_options(self):
        if self.settings.os == "Windows":
            del self.options.fPIC

    def configure(self):
        if self.options.shared:
            self.options.rm_safe("fPIC")

    def layout(self):
        cmake_layout(self)

    def requirements(self):
        pass
        if self.options.with_openssl:
            self.requires("openssl/[>=0]")
        if self.options.get_safe("with_zlib"):
            self.requires("zlib/[>=0]")

    def validate(self):
        check_min_cppstd(self, 14)

        if is_msvc(self) and self.options.shared:
            raise ConanInvalidConfiguration(
                f"{self.ref} doesn't support shared libraries for Visual Studio"
            )

    def generate(self):
        tc = CMakeToolchain(self)
        yes_no = lambda v: "yes" if v else "no"
        tc.variables["WITH_OPENSSL"] = bool(self.options.with_openssl)
        tc.variables["BUILD_TESTING"] = False
        tc.variables["EXTERNAL_CAPNP"] = False
        tc.variables["CAPNP_LITE"] = False
        if (
            Version(self.version) < "2"
        ):  # pylint: disable=conan-condition-evals-to-constant
            tc.cache_variables["CMAKE_POLICY_VERSION_MINIMUM"] = (
                "3.5"  # CMake 4 support (v2 branch does not need this)
            )

        if self.settings.os != "Windows":
            tc.variables["WITH_OPENSSL"] = bool(self.options.with_openssl)
            tc.variables["WITH_ZLIB"] = bool(self.options.with_zlib)

        # Fix rpath on macOS
        if self.settings.os == "Macos":
            tc.variables["CMAKE_INSTALL_RPATH"] = "@loader_path/../lib"

        if not self.options.with_exception:
            tc.extra_cxxflags.append("-fno-exceptions")
            tc.cache_variables["WITH_FIBERS"] = "OFF"

        if self.settings.compiler == "gcc":
            tc.extra_cxxflags.append("-Wno-maybe-uninitialized")

        tc.generate()
        # CMakeDeps(self).generate()

    def build(self):
        cmake = CMake(self)
        cmake.configure()
        cmake.build()

    @property
    def _cmake_folder(self):
        return os.path.join("lib", "cmake", "CapnProto")

    def package(self):
        package_folder = Path(self.package_folder)
        copy(
            self,
            "LICENSE",
            src=self.source_folder,
            dst=str(package_folder / "licenses"),
        )
        CMake(self).install()

        if self.settings.os == "Macos":
            fix_apple_shared_install_name(self)

    def package_info(self):
        self.cpp_info.set_property("cmake_file_name", "")
        self.cpp_info.set_property("cmake_find_mode", "none")
        self.cpp_info.builddirs.append(self._cmake_folder)

    # @property
    # def _capnp_components(self):
    #     def libm():
    #         return ["m"] if self.settings.os in ["Linux", "FreeBSD"] else []

    #     def pthread():
    #         return (
    #             ["pthread"] if self.settings.os in ["Linux", "FreeBSD"] else []
    #         )

    #     def ws2_32():
    #         return ["ws2_32"] if self.settings.os == "Windows" else []

    #     components = {
    #         "capnp": {"requires": ["kj"]},
    #         "capnp-json": {"requires": ["capnp", "kj"]},
    #         "capnp-rpc": {"requires": ["capnp", "kj", "kj-async"]},
    #         "capnpc": {
    #             "requires": ["capnp", "kj"],
    #             "system_libs": libm() + pthread(),
    #         },
    #         "kj": {"system_libs": libm() + pthread()},
    #         "kj-async": {
    #             "requires": ["kj"],
    #             "system_libs": libm() + pthread() + ws2_32(),
    #         },
    #         "kj-http": {"requires": ["kj", "kj-async"]},
    #         "kj-test": {"requires": ["kj"]},
    #     }

    #     if self.options.get_safe("with_zlib"):
    #         components.update(
    #             {"kj-gzip": {"requires": ["kj", "kj-async", "zlib::zlib"]}}
    #         )
    #         components["kj-http"].setdefault("requires", []).append(
    #             "zlib::zlib"
    #         )
    #     if self.options.with_openssl:
    #         components.update(
    #             {
    #                 "kj-tls": {
    #                     "requires": ["kj", "kj-async", "openssl::openssl"]
    #                 }
    #             }
    #         )

    #     components.update(
    #         {
    #             "capnp-websocket": {
    #                 "requires": [
    #                     "capnp",
    #                     "capnp-rpc",
    #                     "kj-http",
    #                     "kj-async",
    #                     "kj",
    #                 ]
    #             }
    #         }
    #     )

    #     return components

    # def package_info(self):
    #     pass

    # self.cpp_info.set_property("cmake_find_mode", "none")
    # self.cpp_info.builddirs.append(self._cmake_folder)

    # self.cpp_info.set_property("cmake_file_name", "CapnProto")
    # self.cpp_info.set_property("cmake_find_mode", "config")
    # capnprotomacros = os.path.join(
    #     self._cmake_folder, "CapnProtoMacros.cmake"
    # )
    # self.cpp_info.set_property("cmake_build_modules", [capnprotomacros])

    # for name, comp_info in self._capnp_components.items():
    #     self.cpp_info.components[name].set_property(
    #         "cmake_target_name", f"CapnProto::{name}"
    #     )
    #     self.cpp_info.components[name].builddirs.append(self._cmake_folder)
    #     self.cpp_info.components[name].set_property(
    #         "pkg_config_name", name
    #     )
    #     self.cpp_info.components[name].libs = [name]
    #     self.cpp_info.components[name].requires = comp_info.get(
    #         "requires", []
    #     )
    #     self.cpp_info.components[name].system_libs = comp_info.get(
    #         "system_libs", []
    #     )
